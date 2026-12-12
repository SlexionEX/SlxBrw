// Minimal self-extracting stub for the Slexion Browser offline installer.
//
// The setup program is a Qt application, so it cannot run before the Qt runtime
// sits next to the executable. This stub is a plain Win32 binary (no Qt, static
// CRT) that unpacks a compressed blob appended to itself into %TEMP%, launches
// the real installer from there, waits for it to exit, and then removes the
// temporary directory.
//
// Container appended after the stub image:
//
//   "SLXSFX01"           8 bytes magic
//   u32                  version (1)
//   u32                  entry count
//   u64                  total uncompressed size
//   repeated entries:
//       u32              name length in bytes (UTF-8, '/'-separated)
//       u32              method: 0 = stored, 1 = XPRESS-Huffman
//       u64              uncompressed size
//       u64              stored size
//       char[nameLen]    relative path
//       char[storedSize] data
//
//   trailer (last 32 bytes of the file):
//       "SLXSFXT1"       8 bytes
//       u64              blob offset
//       u64              blob size
//       "SLXSFXEN"       8 bytes

#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif

#include <windows.h>

#include <cstdio>
#include <cstring>

namespace {

constexpr char kBlobMagic[8] = {'S', 'L', 'X', 'S', 'F', 'X', '0', '1'};
constexpr char kTrailerMagic[8] = {'S', 'L', 'X', 'S', 'F', 'X', 'T', '1'};
constexpr char kTrailerEnd[8] = {'S', 'L', 'X', 'S', 'F', 'X', 'E', 'N'};
constexpr DWORD kTrailerSize = 32;
constexpr wchar_t kLauncher[] = L"SlexionBrowser-Setup.exe";

// --- CompressAPI, resolved dynamically so the stub still loads on systems
// without cabinet.dll's compression entry points (Windows 7).
using HCOMPRESSOR_T = void*;
using PFN_CreateCompressor = BOOL(WINAPI*)(DWORD, void*, HCOMPRESSOR_T*);
using PFN_CreateDecompressor = BOOL(WINAPI*)(DWORD, void*, HCOMPRESSOR_T*);
using PFN_Decompress = BOOL(WINAPI*)(HCOMPRESSOR_T,
                                     const void*,
                                     size_t,
                                     void*,
                                     size_t,
                                     size_t*);
using PFN_CloseHandleApi = BOOL(WINAPI*)(HCOMPRESSOR_T);

PFN_CreateCompressor g_create_compressor = nullptr;
PFN_CreateDecompressor g_create_decompressor = nullptr;
PFN_Decompress g_decompress = nullptr;
PFN_CloseHandleApi g_close_compressor = nullptr;
PFN_CloseHandleApi g_close_decompressor = nullptr;

bool LoadCompressApi() {
  HMODULE cab = ::LoadLibraryW(L"cabinet.dll");
  if (!cab) {
    return false;
  }
  g_create_compressor =
      reinterpret_cast<PFN_CreateCompressor>(::GetProcAddress(cab, "CreateCompressor"));
  g_create_decompressor = reinterpret_cast<PFN_CreateDecompressor>(
      ::GetProcAddress(cab, "CreateDecompressor"));
  g_decompress =
      reinterpret_cast<PFN_Decompress>(::GetProcAddress(cab, "Decompress"));
  g_close_compressor = reinterpret_cast<PFN_CloseHandleApi>(
      ::GetProcAddress(cab, "CloseCompressor"));
  g_close_decompressor = reinterpret_cast<PFN_CloseHandleApi>(
      ::GetProcAddress(cab, "CloseDecompressor"));
  return g_create_decompressor && g_decompress && g_close_decompressor;
}

// COMPRESS_ALGORITHM_XPRESS_HUFF
constexpr DWORD kXpressHuff = 2;

// --- tiny helpers -----------------------------------------------------------

unsigned long long ReadU64(const unsigned char* p) {
  unsigned long long v = 0;
  for (int i = 7; i >= 0; --i) {
    v = (v << 8) | p[i];
  }
  return v;
}

unsigned long ReadU32(const unsigned char* p) {
  return static_cast<unsigned long>(p[0]) | (static_cast<unsigned long>(p[1]) << 8) |
         (static_cast<unsigned long>(p[2]) << 16) |
         (static_cast<unsigned long>(p[3]) << 24);
}

void ShowError(const wchar_t* text) {
  ::MessageBoxW(nullptr, text, L"Slexion Browser 安装程序",
                MB_ICONERROR | MB_OK);
}

// A windowed build has no console, and the splash runs before any other logging
// exists, so every setup step leaves a breadcrumb in %TEMP%\slxstub.log.
void DbgLog(const wchar_t* text) {
  wchar_t temp[MAX_PATH];
  if (!::GetTempPathW(MAX_PATH, temp)) {
    return;
  }
  wchar_t path[MAX_PATH * 2];
  swprintf_s(path, MAX_PATH * 2, L"%sslxstub.log", temp);
  HANDLE file = ::CreateFileW(path, FILE_APPEND_DATA, FILE_SHARE_READ, nullptr,
                              OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
  if (file == INVALID_HANDLE_VALUE) {
    return;
  }
  SYSTEMTIME now;
  ::GetLocalTime(&now);
  wchar_t line[1200];
  swprintf_s(line, 1200, L"[%02u:%02u:%02u.%03u] %s\r\n",
             static_cast<unsigned>(now.wHour), static_cast<unsigned>(now.wMinute),
             static_cast<unsigned>(now.wSecond),
             static_cast<unsigned>(now.wMilliseconds), text);
  // UTF-8 rather than UTF-16: the file is read with plain tools (cat, grep,
  // editors defaulting to ANSI), and a UTF-16 dump looks like spaced-out text.
  char utf8[2400];
  const int bytes = ::WideCharToMultiByte(CP_UTF8, 0, line, -1, utf8,
                                          static_cast<int>(sizeof(utf8)),
                                          nullptr, nullptr);
  DWORD written = 0;
  if (bytes > 1) {
    ::WriteFile(file, utf8, static_cast<DWORD>(bytes - 1), &written, nullptr);
  }
  ::CloseHandle(file);
}

// --- splash ------------------------------------------------------------------
// Unpacking ~200 MiB takes several seconds; double-clicking into a silent void
// reads as "nothing happened". A tiny borderless window doubles as the progress
// indicator until the real installer takes over.

HWND g_splash = nullptr;
int g_splash_percent = 0;
int g_sweep_x = -240;          // leading edge of the scanning beam
ULONGLONG g_splash_shown_at = 0;
constexpr UINT_PTR kSweepTimer = 1;

// Off-screen buffer. Without it every 24 ms tick erases the window and then
// paints the text and the progress bar in several separate GDI calls, and the
// intermediate states are visible: that is the flicker. Drawing into a memory
// DC and blitting once makes the update atomic.
HDC g_mem_dc = nullptr;
HBITMAP g_mem_bmp = nullptr;
HGDIOBJ g_mem_old = nullptr;
int g_mem_w = 0;
int g_mem_h = 0;

void ReleaseSplashBuffer() {
  if (g_mem_dc) {
    if (g_mem_old) {
      ::SelectObject(g_mem_dc, g_mem_old);
    }
    ::DeleteDC(g_mem_dc);
    g_mem_dc = nullptr;
  }
  if (g_mem_bmp) {
    ::DeleteObject(g_mem_bmp);
    g_mem_bmp = nullptr;
  }
  g_mem_old = nullptr;
  g_mem_w = 0;
  g_mem_h = 0;
}

bool EnsureSplashBuffer(HWND hwnd, int w, int h) {
  if (g_mem_dc && g_mem_w == w && g_mem_h == h) {
    return true;
  }
  ReleaseSplashBuffer();
  HDC screen = ::GetDC(hwnd);
  HDC mem = ::CreateCompatibleDC(screen);
  HBITMAP bmp = ::CreateCompatibleBitmap(screen, w, h);
  ::ReleaseDC(hwnd, screen);
  if (!mem || !bmp) {
    if (mem) {
      ::DeleteDC(mem);
    }
    if (bmp) {
      ::DeleteObject(bmp);
    }
    return false;
  }
  g_mem_dc = mem;
  g_mem_bmp = bmp;
  g_mem_old = ::SelectObject(mem, bmp);
  g_mem_w = w;
  g_mem_h = h;
  DbgLog(L"splash: double buffered");
  return true;
}

LRESULT CALLBACK SplashProc(HWND hwnd, UINT msg, WPARAM wparam, LPARAM lparam) {
  if (msg == WM_TIMER && wparam == kSweepTimer) {
    RECT rc;
    ::GetClientRect(hwnd, &rc);
    g_sweep_x += 9;
    if (g_sweep_x > rc.right + 240) {
      g_sweep_x = -240;
    }
    ::InvalidateRect(hwnd, nullptr, FALSE);
    return 0;
  }
  if (msg == WM_PAINT) {
    PAINTSTRUCT ps;
    HDC wnd_dc = ::BeginPaint(hwnd, &ps);
    RECT rc;
    ::GetClientRect(hwnd, &rc);
    const int cw = rc.right;
    const int ch = rc.bottom;

    const bool buffered = EnsureSplashBuffer(hwnd, cw, ch);
    HDC dc = buffered ? g_mem_dc : wnd_dc;

    HBRUSH bg = ::CreateSolidBrush(RGB(4, 12, 18));
    ::FillRect(dc, &rc, bg);
    ::DeleteObject(bg);

    // Single scanning beam: a 240 px gradient tail with a 2 px bright edge.
    // GDI only reaches the beam through a colour gradient, not alpha, so the
    // tail darkens towards the background colour instead of fading out.
    if (g_sweep_x > -240 && g_sweep_x < rc.right + 240) {
      TRIVERTEX vtx[3];
      vtx[0].x = g_sweep_x - 240;
      vtx[0].y = 0;
      vtx[0].Red = 0x0400;
      vtx[0].Green = 0x0c00;
      vtx[0].Blue = 0x1200;
      vtx[0].Alpha = 0;
      vtx[1].x = g_sweep_x;
      vtx[1].y = 0;
      vtx[1].Red = 0x0b00;
      vtx[1].Green = 0x5a00;
      vtx[1].Blue = 0x6a00;
      vtx[1].Alpha = 0;
      vtx[2].x = g_sweep_x + 2;
      vtx[2].y = 0;
      vtx[2].Red = 0x2200;
      vtx[2].Green = 0xe600;
      vtx[2].Blue = 0xff00;
      vtx[2].Alpha = 0;
      GRADIENT_RECT grad{0, 1};
      ::GradientFill(dc, vtx, 2, &grad, 1, GRADIENT_FILL_RECT_H);
      GRADIENT_RECT edge{1, 2};
      ::GradientFill(dc, vtx, 3, &edge, 1, GRADIENT_FILL_RECT_H);
    }

    HPEN pen = ::CreatePen(PS_SOLID, 1, RGB(26, 120, 140));
    HGDIOBJ old_pen = ::SelectObject(dc, pen);
    HGDIOBJ old_brush = ::SelectObject(dc, ::GetStockObject(NULL_BRUSH));
    ::Rectangle(dc, 0, 0, rc.right, rc.bottom);

    ::SetBkMode(dc, TRANSPARENT);
    ::SetTextColor(dc, RGB(234, 255, 255));
    HFONT title_font = ::CreateFontW(-25, 0, 0, 0, FW_BOLD, FALSE, FALSE, FALSE,
                                     DEFAULT_CHARSET, OUT_DEFAULT_PRECIS,
                                     CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY,
                                     DEFAULT_PITCH, L"Segoe UI");
    HGDIOBJ old_font = ::SelectObject(dc, title_font);
    RECT title{24, 18, rc.right - 24, 54};
    ::DrawTextW(dc, L"SLEXION  BROWSER", -1, &title, DT_LEFT | DT_SINGLELINE);

    ::SetTextColor(dc, RGB(120, 200, 220));
    HFONT sub_font = ::CreateFontW(-13, 0, 0, 0, FW_NORMAL, FALSE, FALSE, FALSE,
                                   DEFAULT_CHARSET, OUT_DEFAULT_PRECIS,
                                   CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY,
                                   DEFAULT_PITCH, L"Consolas");
    ::SelectObject(dc, sub_font);
    RECT sub{24, 60, rc.right - 24, 82};
    ::DrawTextW(dc, L"正在准备安装程序，请稍候…", -1, &sub,
                DT_LEFT | DT_SINGLELINE);

    // Progress trough.
    RECT track{24, 100, rc.right - 24, 108};
    HBRUSH trough = ::CreateSolidBrush(RGB(12, 32, 42));
    ::FillRect(dc, &track, trough);
    ::DeleteObject(trough);

    const int span = track.right - track.left;
    const int filled = span * g_splash_percent / 100;
    if (filled > 0) {
      RECT bar{track.left, track.top, track.left + filled, track.bottom};
      HBRUSH fill = ::CreateSolidBrush(RGB(34, 230, 255));
      ::FillRect(dc, &bar, fill);
      ::DeleteObject(fill);
    }

    wchar_t pct[16];
    swprintf_s(pct, 16, L"%d %%", g_splash_percent);
    ::SetTextColor(dc, RGB(34, 230, 255));
    RECT pct_rc{24, 112, rc.right - 24, 134};
    ::DrawTextW(dc, pct, -1, &pct_rc, DT_RIGHT | DT_SINGLELINE);

    ::SelectObject(dc, old_font);
    ::DeleteObject(title_font);
    ::DeleteObject(sub_font);
    ::SelectObject(dc, old_pen);
    ::SelectObject(dc, old_brush);
    ::DeleteObject(pen);

    // One atomic blit per frame; the window never shows a half-painted state.
    if (buffered) {
      ::BitBlt(wnd_dc, 0, 0, cw, ch, g_mem_dc, 0, 0, SRCCOPY);
    }
    ::EndPaint(hwnd, &ps);
    return 0;
  }
  if (msg == WM_ERASEBKGND) {
    return 1;
  }
  if (msg == WM_DESTROY) {
    ReleaseSplashBuffer();
  }
  // The lparam has to reach DefWindowProc intact: WM_NCCREATE carries the
  // CREATESTRUCT pointer and the window is abandoned if that message is not
  // answered with TRUE. Passing 0 here silently made CreateWindowEx fail.
  return ::DefWindowProcW(hwnd, msg, wparam, lparam);
}

void CreateSplash() {
  DbgLog(L"splash: begin");
  HINSTANCE inst = ::GetModuleHandleW(nullptr);
  WNDCLASSW wc{};
  wc.lpfnWndProc = SplashProc;
  wc.hInstance = inst;
  wc.lpszClassName = L"SlxSetupSplash";
  wc.hCursor = ::LoadCursorW(nullptr, IDC_ARROW);
  if (!::RegisterClassW(&wc)) {
    DbgLog(L"splash: RegisterClassW failed");
  }

  const int width = 520;
  const int height = 146;
  const int x = (::GetSystemMetrics(SM_CXSCREEN) - width) / 2;
  const int y = (::GetSystemMetrics(SM_CYSCREEN) - height) / 2;
  g_splash = ::CreateWindowExW(WS_EX_TOPMOST, L"SlxSetupSplash",
                               L"Slexion Browser 安装程序",
                               WS_POPUP, x, y, width, height, nullptr, nullptr,
                               inst, nullptr);
  // Capture immediately: everything below (including DbgLog) overwrites the
  // thread's last-error value, which is how this failure was misread as err=0.
  const DWORD create_err = ::GetLastError();
  if (!g_splash) {
    wchar_t msg[160];
    swprintf_s(msg, 160, L"splash: CreateWindowExW FAILED err=%lu",
               create_err);
    DbgLog(msg);
    return;
  }
  // Same 10 px corner radius as the main installer window. Region units are
  // full ellipse sizes, so the diameter is radius * 2.
  HRGN region = ::CreateRoundRectRgn(0, 0, width + 1, height + 1, 20, 20);
  if (region) {
    ::SetWindowRgn(g_splash, region, TRUE);
  }
  ::ShowWindow(g_splash, SW_SHOW);
  ::UpdateWindow(g_splash);
  g_splash_shown_at = ::GetTickCount64();
  ::SetTimer(g_splash, kSweepTimer, 24, nullptr);
  DbgLog(L"splash: shown");
}

void PumpSplash(int percent) {
  g_splash_percent = percent > 100 ? 100 : percent;
  if (g_splash) {
    ::InvalidateRect(g_splash, nullptr, FALSE);
    ::UpdateWindow(g_splash);
  }
  MSG msg;
  while (::PeekMessageW(&msg, nullptr, 0, 0, PM_REMOVE)) {
    ::TranslateMessage(&msg);
    ::DispatchMessageW(&msg);
  }
}

// Unpacking a 200 MiB payload can finish in well under a second on NVMe, which
// makes the splash flash by too fast to register. Hold it for a moment so the
// window reads as "starting up" rather than a rendering glitch.
void HoldSplash(UINT minimum_ms) {
  if (!g_splash_shown_at) {
    return;
  }
  while (::GetTickCount64() - g_splash_shown_at < minimum_ms) {
    MSG msg;
    while (::PeekMessageW(&msg, nullptr, 0, 0, PM_REMOVE)) {
      ::TranslateMessage(&msg);
      ::DispatchMessageW(&msg);
    }
    ::Sleep(16);
  }
}

// Waits for the real installer to put its first window on screen while the
// splash keeps animating. Destroying the splash first left a blank gap between
// the two windows, which read as the screen flashing.
struct ChildWindowSearch {
  DWORD pid;
  HWND found;
};

BOOL CALLBACK FindChildWindowProc(HWND hwnd, LPARAM param) {
  auto* search = reinterpret_cast<ChildWindowSearch*>(param);
  DWORD pid = 0;
  ::GetWindowThreadProcessId(hwnd, &pid);
  if (pid != search->pid || !::IsWindowVisible(hwnd)) {
    return TRUE;
  }
  if (::GetWindow(hwnd, GW_OWNER) != nullptr) {
    return TRUE;  // owned popups are not the main window
  }
  RECT rc{};
  if (!::GetWindowRect(hwnd, &rc)) {
    return TRUE;
  }
  if (rc.right - rc.left < 200 || rc.bottom - rc.top < 200) {
    return TRUE;
  }
  search->found = hwnd;
  return FALSE;
}

void PumpUntilChildWindow(DWORD pid, int timeout_ms) {
  const ULONGLONG start = ::GetTickCount64();
  while (::GetTickCount64() - start < static_cast<ULONGLONG>(timeout_ms)) {
    ChildWindowSearch search{pid, nullptr};
    ::EnumWindows(FindChildWindowProc, reinterpret_cast<LPARAM>(&search));
    if (search.found) {
      DbgLog(L"splash: child window ready");
      PumpSplash(g_splash_percent);  // let it paint one frame
      ::Sleep(150);
      return;
    }
    PumpSplash(g_splash_percent);
    ::Sleep(30);
  }
}

void DestroySplash() {
  if (g_splash) {
    ::KillTimer(g_splash, kSweepTimer);
    ::DestroyWindow(g_splash);
    g_splash = nullptr;
    DbgLog(L"splash: destroyed");
  }
}

// Every fatal path must tear the splash down before showing the message box,
// otherwise a topmost window that no longer pumps messages sits on top of the
// error dialog.
int Fail(const wchar_t* text) {
  DestroySplash();
  ShowError(text);
  return 1;
}

bool MakeDirs(const wchar_t* full_path) {
  wchar_t buffer[MAX_PATH * 2];
  wcsncpy_s(buffer, MAX_PATH * 2, full_path, _TRUNCATE);
  for (wchar_t* p = buffer + 1; *p; ++p) {
    if (*p == L'\\' || *p == L'/') {
      wchar_t saved = *p;
      *p = 0;
      ::CreateDirectoryW(buffer, nullptr);
      *p = saved;
    }
  }
  ::CreateDirectoryW(buffer, nullptr);
  return true;
}

// Deletes a directory tree. Used to clean the extraction folder after the
// installer has finished.
void RemoveTree(const wchar_t* path) {
  wchar_t pattern[MAX_PATH * 2];
  swprintf_s(pattern, MAX_PATH * 2, L"%s\\*", path);

  WIN32_FIND_DATAW fd;
  HANDLE h = ::FindFirstFileW(pattern, &fd);
  if (h != INVALID_HANDLE_VALUE) {
    do {
      if (wcscmp(fd.cFileName, L".") == 0 || wcscmp(fd.cFileName, L"..") == 0) {
        continue;
      }
      wchar_t child[MAX_PATH * 2];
      swprintf_s(child, MAX_PATH * 2, L"%s\\%s", path, fd.cFileName);
      if (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) {
        RemoveTree(child);
      } else {
        ::SetFileAttributesW(child, FILE_ATTRIBUTE_NORMAL);
        ::DeleteFileW(child);
      }
    } while (::FindNextFileW(h, &fd));
    ::FindClose(h);
  }
  ::RemoveDirectoryW(path);
}

// Recovers the arguments that follow argv[0], so flags such as --auto reach the
// inner installer.
const wchar_t* ArgumentsOnly(const wchar_t* cmd_line) {
  if (!cmd_line) {
    return L"";
  }
  if (*cmd_line == L'"') {
    ++cmd_line;
    while (*cmd_line && *cmd_line != L'"') {
      ++cmd_line;
    }
    if (*cmd_line == L'"') {
      ++cmd_line;
    }
  } else {
    while (*cmd_line && *cmd_line != L' ' && *cmd_line != L'\t') {
      ++cmd_line;
    }
  }
  while (*cmd_line == L' ' || *cmd_line == L'\t') {
    ++cmd_line;
  }
  return cmd_line;
}

}  // namespace

int WINAPI wWinMain(HINSTANCE, HINSTANCE, LPWSTR, int) {
  // The splash comes up before anything else. Reading a 200 MiB file header and
  // validating the container is quick, but it is still long enough for the
  // double-click to read as "nothing happened" if the window is not on screen
  // yet - and on a cold, antivirus-scanned file it can take seconds.
  CreateSplash();
  PumpSplash(0);
  DbgLog(L"stub: start");
  wchar_t self[MAX_PATH];
  if (!::GetModuleFileNameW(nullptr, self, MAX_PATH)) {
    return Fail(L"无法定位安装包自身。");
  }

  HANDLE file = ::CreateFileW(self, GENERIC_READ, FILE_SHARE_READ, nullptr,
                              OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
  if (file == INVALID_HANDLE_VALUE) {
    return Fail(L"无法读取安装包自身。");
  }

  LARGE_INTEGER size{};
  ::GetFileSizeEx(file, &size);
  if (size.QuadPart <= kTrailerSize) {
    ::CloseHandle(file);
    return Fail(L"安装包不完整（缺少负载数据）。");
  }

  unsigned char trailer[kTrailerSize];
  LARGE_INTEGER pos;
  pos.QuadPart = size.QuadPart - kTrailerSize;
  ::SetFilePointerEx(file, pos, nullptr, FILE_BEGIN);
  DWORD read = 0;
  if (!::ReadFile(file, trailer, kTrailerSize, &read, nullptr) ||
      read != kTrailerSize || memcmp(trailer, kTrailerMagic, 8) != 0 ||
      memcmp(trailer + 24, kTrailerEnd, 8) != 0) {
    ::CloseHandle(file);
    return Fail(L"此文件不是完整的 Slexion Browser 安装包。");
  }

  const unsigned long long blob_offset = ReadU64(trailer + 8);
  const unsigned long long blob_size = ReadU64(trailer + 16);
  if (blob_offset == 0 || blob_offset + blob_size > static_cast<unsigned long long>(size.QuadPart)) {
    ::CloseHandle(file);
    return Fail(L"安装包负载偏移非法。");
  }

  pos.QuadPart = static_cast<LONGLONG>(blob_offset);
  ::SetFilePointerEx(file, pos, nullptr, FILE_BEGIN);

  unsigned char header[24];
  if (!::ReadFile(file, header, 24, &read, nullptr) || read != 24 ||
      memcmp(header, kBlobMagic, 8) != 0) {
    ::CloseHandle(file);
    return Fail(L"安装包负载格式不匹配。");
  }
  const unsigned long version = ReadU32(header + 8);
  const unsigned long count = ReadU32(header + 12);
  if (version != 1 || count == 0 || count > 4096) {
    ::CloseHandle(file);
    return Fail(L"安装包负载版本不受支持。");
  }

  if (!LoadCompressApi()) {
    ::CloseHandle(file);
    return Fail(L"当前系统不支持解压此安装包（需要 Windows 8 或更高版本）。");
  }

  wchar_t temp_root[MAX_PATH];
  if (!::GetTempPathW(MAX_PATH, temp_root)) {
    ::CloseHandle(file);
    return Fail(L"无法定位临时目录。");
  }
  wchar_t work_dir[MAX_PATH];
  swprintf_s(work_dir, MAX_PATH, L"%sSlxSetup_%lu", temp_root,
             ::GetCurrentProcessId());
  RemoveTree(work_dir);
  MakeDirs(work_dir);

  for (unsigned long i = 0; i < count; ++i) {
    unsigned char entry[24];
    if (!::ReadFile(file, entry, 24, &read, nullptr) || read != 24) {
      ::CloseHandle(file);
      return Fail(L"安装包数据已损坏。");
    }
    const unsigned long name_len = ReadU32(entry);
    const unsigned long method = ReadU32(entry + 4);
    const unsigned long long raw_size = ReadU64(entry + 8);
    const unsigned long long stored_size = ReadU64(entry + 16);
    if (name_len == 0 || name_len > 4096 || stored_size > (512ull << 20)) {
      ::CloseHandle(file);
      return Fail(L"安装包数据已损坏。");
    }

    char name_utf8[4097];
    if (!::ReadFile(file, name_utf8, name_len, &read, nullptr) || read != name_len) {
      ::CloseHandle(file);
      return Fail(L"安装包数据已损坏。");
    }
    name_utf8[name_len] = 0;

    wchar_t rel[MAX_PATH];
    ::MultiByteToWideChar(CP_UTF8, 0, name_utf8, -1, rel, MAX_PATH);
    for (wchar_t* p = rel; *p; ++p) {
      if (*p == L'/') {
        *p = L'\\';
      }
    }

    wchar_t out_path[MAX_PATH * 2];
    swprintf_s(out_path, MAX_PATH * 2, L"%s\\%s", work_dir, rel);

    // Ensure the parent directory exists.
    wchar_t parent[MAX_PATH * 2];
    wcsncpy_s(parent, MAX_PATH * 2, out_path, _TRUNCATE);
    wchar_t* slash = wcsrchr(parent, L'\\');
    if (slash) {
      *slash = 0;
      MakeDirs(parent);
    }

    HANDLE out = ::CreateFileW(out_path, GENERIC_WRITE, 0, nullptr,
                               CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (out == INVALID_HANDLE_VALUE) {
      ::CloseHandle(file);
      return Fail(L"无法写入临时文件，请检查磁盘空间或杀毒软件拦截。");
    }

    if (stored_size > 0) {
      auto* blob = static_cast<unsigned char*>(::HeapAlloc(
          ::GetProcessHeap(), 0, static_cast<SIZE_T>(stored_size)));
      if (!blob) {
        ::CloseHandle(out);
        ::CloseHandle(file);
        return Fail(L"内存不足，无法解压安装包。");
      }
      if (!::ReadFile(file, blob, static_cast<DWORD>(stored_size), &read, nullptr) ||
          read != stored_size) {
        ::HeapFree(::GetProcessHeap(), 0, blob);
        ::CloseHandle(out);
        ::CloseHandle(file);
        return Fail(L"安装包数据已损坏。");
      }

      if (method == 1) {
        auto* plain = static_cast<unsigned char*>(
            ::HeapAlloc(::GetProcessHeap(), 0, static_cast<SIZE_T>(raw_size)));
        HCOMPRESSOR_T comp = nullptr;
        size_t written = 0;
        bool ok = plain &&
                  g_create_decompressor(kXpressHuff, nullptr, &comp) &&
                  g_decompress(comp, blob, static_cast<size_t>(stored_size),
                               plain, static_cast<size_t>(raw_size), &written) &&
                  written == raw_size;
        if (comp) {
          g_close_decompressor(comp);
        }
        if (ok) {
          DWORD wrote = 0;
          ok = ::WriteFile(out, plain, static_cast<DWORD>(raw_size), &wrote,
                           nullptr) &&
               wrote == raw_size;
        }
        if (plain) {
          ::HeapFree(::GetProcessHeap(), 0, plain);
        }
        if (!ok) {
          ::HeapFree(::GetProcessHeap(), 0, blob);
          ::CloseHandle(out);
          ::CloseHandle(file);
          return Fail(L"解压安装包失败。");
        }
      } else {
        DWORD wrote = 0;
        ::WriteFile(out, blob, static_cast<DWORD>(stored_size), &wrote, nullptr);
      }
      ::HeapFree(::GetProcessHeap(), 0, blob);
    }

    ::CloseHandle(out);
    PumpSplash(static_cast<int>((i + 1) * 100 / count));
  }

  ::CloseHandle(file);
  DbgLog(L"stub: unpacked, launching installer");
  // Keep the splash on screen from here on; it is only dismissed once the Qt
  // installer has actually painted its own window.
  HoldSplash(600);

  wchar_t launcher[MAX_PATH * 2];
  swprintf_s(launcher, MAX_PATH * 2, L"%s\\%s", work_dir, kLauncher);

  wchar_t cmd_line[MAX_PATH * 4];
  swprintf_s(cmd_line, MAX_PATH * 4, L"\"%s\" %s", launcher,
             ArgumentsOnly(::GetCommandLineW()));

  STARTUPINFOW si{};
  si.cb = sizeof(si);
  PROCESS_INFORMATION pi{};
  if (!::CreateProcessW(launcher, cmd_line, nullptr, nullptr, FALSE, 0, nullptr,
                        work_dir, &si, &pi)) {
    RemoveTree(work_dir);
    return Fail(L"无法启动安装程序。");
  }

  PumpUntilChildWindow(pi.dwProcessId, 15000);
  DestroySplash();

  ::WaitForSingleObject(pi.hProcess, INFINITE);
  ::CloseHandle(pi.hThread);
  ::CloseHandle(pi.hProcess);
  RemoveTree(work_dir);
  return 0;
}
