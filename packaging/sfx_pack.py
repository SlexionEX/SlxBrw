#!/usr/bin/env python3
"""Wrap the Qt installer into a single self-extracting executable.

The stub (sfx_main.cpp) cannot be built with Qt, so the payload here is the Qt
runtime + the setup program itself, compressed with the Windows CompressAPI
(XPRESS-Huffman) so no third-party archiver is needed at build time.

Container layout is documented at the top of sfx_main.cpp.
"""

import ctypes
import ctypes.wintypes as wt
import os
import struct
import subprocess
import sys

BLOB_MAGIC = b"SLXSFX01"
TRAILER_MAGIC = b"SLXSFXT1"
TRAILER_END = b"SLXSFXEN"
XPRESS_HUFF = 2
STUB_NAME = "SlxSetupStub.exe"
LAUNCHER = "SlexionBrowser-Setup.exe"

cab = ctypes.WinDLL("cabinet")
cab.CreateCompressor.argtypes = [wt.DWORD, ctypes.c_void_p,
                                 ctypes.POINTER(ctypes.c_void_p)]
cab.CreateCompressor.restype = wt.BOOL
cab.Compress.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                         ctypes.c_void_p, ctypes.c_size_t,
                         ctypes.POINTER(ctypes.c_size_t)]
cab.Compress.restype = wt.BOOL
cab.CloseCompressor.argtypes = [ctypes.c_void_p]
cab.CloseCompressor.restype = wt.BOOL


def compress(data: bytes) -> bytes:
    comp = ctypes.c_void_p()
    if not cab.CreateCompressor(XPRESS_HUFF, None, ctypes.byref(comp)):
        raise OSError("CreateCompressor failed")
    try:
        cap = len(data) + 65536
        out = ctypes.create_string_buffer(cap)
        written = ctypes.c_size_t()
        ok = cab.Compress(comp, data, len(data), out, cap,
                          ctypes.byref(written))
        if not ok:
            raise OSError("Compress failed")
        return out.raw[:written.value]
    finally:
        cab.CloseCompressor(comp)


def build_blob(root: str, out_path: str) -> int:
    entries = []
    for dirpath, _dirs, names in os.walk(root):
        for name in names:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace("\\", "/")
            entries.append((rel, full))
    entries.sort(key=lambda item: item[0])

    total_raw = sum(os.path.getsize(f) for _r, f in entries)
    saved = 0

    with open(out_path, "wb") as out:
        out.write(BLOB_MAGIC)
        out.write(struct.pack("<IIQ", 1, len(entries), total_raw))
        for rel, full in entries:
            with open(full, "rb") as fh:
                raw = fh.read()
            method = 0
            blob = raw
            # Files already compressed (the setup exe carries a zlib payload)
            # gain nothing and only cost time.
            if len(raw) > 4096 and not rel.lower().endswith(".exe"):
                packed = compress(raw)
                if len(packed) < len(raw):
                    method = 1
                    blob = packed
                    saved += len(raw) - len(packed)
            name = rel.encode("utf-8")
            out.write(struct.pack("<IIQQ", len(name), method, len(raw),
                                  len(blob)))
            out.write(name)
            out.write(blob)
            print(f"  {rel:<56} {len(raw)/1048576:7.2f} -> "
                  f"{len(blob)/1048576:7.2f} MiB")

    size = os.path.getsize(out_path)
    print(f"\nblob: {size/1048576:.1f} MiB for {len(entries)} files "
          f"(raw {total_raw/1048576:.1f} MiB, saved {saved/1048576:.1f} MiB)")
    return size


def build_stub(out_path: str) -> None:
    root = os.path.dirname(os.path.abspath(__file__))
    mingw = os.environ.get("SLX_MINGW_BIN") or os.path.join(
        "D:/Programs/Qt/Tools/mingw1310_64/bin")
    src = os.path.join(root, "sfx", "sfx_main.cpp")
    rc = os.path.join(root, "sfx", "sfx.rc")
    res = os.path.join(root, "sfx", "sfx_res.o")

    if not os.path.isfile(os.path.join(mingw, "g++.exe")):
        raise SystemExit(
            "MinGW g++ not found in %s\n"
            "Set SLX_MINGW_BIN to the directory holding g++.exe / windres.exe."
            % mingw)

    cmd = [os.path.join(mingw, "g++.exe"), "-O2", "-s", "-municode",
           "-mwindows", "-static", "-DUNICODE", "-D_UNICODE",
           "-o", out_path, src, "-lmsimg32"]
    if os.path.isfile(rc):
        print("compiling resources")
        subprocess.run([
            os.path.join(mingw, "windres.exe"), "-I", os.path.join(root, "sfx"),
            "-O", "coff", rc, "-o", res
        ], check=True)
        cmd.insert(-1, res)
    print("building stub:", " ".join(cmd))
    subprocess.run(cmd, check=True)


def assemble(stub_path: str, blob_path: str, out_path: str) -> int:
    with open(stub_path, "rb") as fh:
        stub = fh.read()
    with open(blob_path, "rb") as fh:
        blob = fh.read()
    offset = len(stub)
    trailer = TRAILER_MAGIC + struct.pack("<QQ", offset, len(blob)) + TRAILER_END
    with open(out_path, "wb") as out:
        out.write(stub)
        out.write(blob)
        out.write(trailer)
    return os.path.getsize(out_path)


def main() -> int:
    root = os.path.dirname(os.path.abspath(__file__))
    runtime = os.path.join(root, "setup_runtime")
    if not os.path.isfile(os.path.join(runtime, LAUNCHER)):
        print(f"missing {LAUNCHER} in {runtime}", file=sys.stderr)
        return 2

    stub_path = os.path.join(root, "sfx", STUB_NAME)
    blob_path = os.path.join(root, "sfx", "runtime.bin")
    final_path = os.path.join(root, "SlexionBrowser-Setup-Single.exe")

    build_stub(stub_path)
    build_blob(runtime, blob_path)
    size = assemble(stub_path, blob_path, final_path)
    print(f"\nsingle-file installer: {final_path} ({size/1048576:.1f} MiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
