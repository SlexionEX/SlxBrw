#include "installer.h"

#include <QCoreApplication>
#include <QDataStream>
#include <QDateTime>
#include <QDir>
#include <QElapsedTimer>
#include <QFile>
#include <QFileInfo>
#include <QProcess>
#include <QStandardPaths>
#include <QStringList>
#include <QtGlobal>

#include <cstring>

#include <windows.h>
#include <shlobj.h>
#include <objbase.h>

namespace {

constexpr char kPayloadMagic[8] = {'S', 'L', 'X', 'P', 'A', 'Y', '0', '1'};
constexpr char kTrailerMagic[8] = {'S', 'L', 'X', 'T', 'R', 'A', 'I', 'L'};
constexpr char kTrailerEnd[8] = {'S', 'L', 'X', 'E', 'N', 'D', '!', '!'};
constexpr int kTrailerSize = 32;

QString NativePath(const QString& path) {
  return QDir::toNativeSeparators(path);
}

// RAII apartment so every early return in InstallThread::run() unwinds COM.
class ComApartment {
 public:
  ComApartment() : hr_(CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED)) {}
  ~ComApartment() {
    if (SUCCEEDED(hr_)) {
      CoUninitialize();
    }
  }
  ComApartment(const ComApartment&) = delete;
  ComApartment& operator=(const ComApartment&) = delete;

  bool ok() const { return SUCCEEDED(hr_); }

 private:
  HRESULT hr_;
};

// Creates a .lnk pointing at the installed browser. Shell links are still the
// only way to get a shortcut with a proper icon and working directory.
bool CreateShortcut(const QString& link_path,
                    const QString& target_path,
                    const QString& working_dir) {
  IShellLinkW* shell_link = nullptr;
  HRESULT hr = CoCreateInstance(CLSID_ShellLink, nullptr, CLSCTX_INPROC_SERVER,
                                IID_IShellLinkW, reinterpret_cast<void**>(
                                                    &shell_link));
  if (FAILED(hr) || !shell_link) {
    qWarning("CoCreateInstance(CLSID_ShellLink) failed: 0x%08lx",
             static_cast<unsigned long>(hr));
    return false;
  }

  const std::wstring target = NativePath(target_path).toStdWString();
  const std::wstring workdir = NativePath(working_dir).toStdWString();
  shell_link->SetPath(target.c_str());
  shell_link->SetWorkingDirectory(workdir.c_str());
  shell_link->SetIconLocation(target.c_str(), 0);
  shell_link->SetDescription(L"Slexion Browser");

  IPersistFile* persist = nullptr;
  hr = shell_link->QueryInterface(IID_IPersistFile,
                                  reinterpret_cast<void**>(&persist));
  if (SUCCEEDED(hr) && persist) {
    const std::wstring link = NativePath(link_path).toStdWString();
    hr = persist->Save(link.c_str(), TRUE);
    persist->Release();
    if (FAILED(hr)) {
      qWarning("IPersistFile::Save failed for %s: 0x%08lx",
               qPrintable(link_path), static_cast<unsigned long>(hr));
    }
  }
  shell_link->Release();
  return SUCCEEDED(hr);
}

}  // namespace

InstallThread::InstallThread(QString exePath, QString targetDir, QObject* parent)
    : QThread(parent),
      exe_path_(std::move(exePath)),
      target_dir_(std::move(targetDir)) {}

void InstallThread::run() {
  // CoCreateInstance(CLSID_ShellLink) needs an initialized apartment on THIS
  // thread; without it the desktop / start menu shortcuts silently never get
  // written. The main thread's CoInitializeEx does not carry over.
  const ComApartment com;

  QFile file(exe_path_);
  if (!file.open(QIODevice::ReadOnly)) {
    emit Done(false, QStringLiteral("无法读取安装包自身：%1").arg(file.errorString()));
    return;
  }

  const qint64 file_size = file.size();
  if (file_size <= kTrailerSize) {
    emit Done(false, QStringLiteral("安装包已损坏（缺少负载数据）"));
    return;
  }

  if (!file.seek(file_size - kTrailerSize)) {
    emit Done(false, QStringLiteral("安装包定位失败"));
    return;
  }
  const QByteArray trailer = file.read(kTrailerSize);
  if (trailer.size() != kTrailerSize ||
      memcmp(trailer.constData(), kTrailerMagic, 8) != 0 ||
      memcmp(trailer.constData() + 24, kTrailerEnd, 8) != 0) {
    emit Done(false,
              QStringLiteral("此文件不是完整的离线安装包（未找到内嵌负载）"));
    return;
  }

  quint64 payload_offset = 0;
  quint64 payload_size = 0;
  memcpy(&payload_offset, trailer.constData() + 8, sizeof(quint64));
  memcpy(&payload_size, trailer.constData() + 16, sizeof(quint64));
  if (payload_offset <= 0 ||
      payload_offset + payload_size > static_cast<quint64>(file_size)) {
    emit Done(false, QStringLiteral("安装包负载偏移非法"));
    return;
  }

  if (!file.seek(static_cast<qint64>(payload_offset))) {
    emit Done(false, QStringLiteral("安装包负载定位失败"));
    return;
  }

  QDataStream stream(&file);
  stream.setByteOrder(QDataStream::LittleEndian);

  char magic[8] = {0};
  if (file.read(magic, 8) != 8 || memcmp(magic, kPayloadMagic, 8) != 0) {
    emit Done(false, QStringLiteral("安装包负载格式不匹配"));
    return;
  }

  quint32 version = 0;
  quint32 count = 0;
  quint64 total_raw = 0;
  stream >> version >> count >> total_raw;
  if (version != 1 || count == 0) {
    emit Done(false, QStringLiteral("安装包负载版本不受支持"));
    return;
  }

  emit Log(QStringLiteral("负载校验通过：%1 个文件 / %2 MiB")
               .arg(count)
               .arg(QString::number(total_raw / 1048576.0, 'f', 1)));

  if (!QDir().mkpath(target_dir_)) {
    emit Done(false, QStringLiteral("无法创建安装目录：%1").arg(target_dir_));
    return;
  }

  qint64 done = 0;
  for (quint32 i = 0; i < count; ++i) {
    if (cancelled_.load()) {
      emit Done(false, QStringLiteral("已取消"));
      return;
    }
    if (!ExtractEntry(stream, file, target_dir_, &done,
                      static_cast<qint64>(total_raw))) {
      emit Done(false, QStringLiteral("解压失败，安装未完成"));
      return;
    }
  }

  if (cancelled_.load()) {
    emit Done(false, QStringLiteral("已取消"));
    return;
  }

  QString error;
  if (!WriteLauncherExtras(target_dir_, &error)) {
    emit Done(false, error);
    return;
  }

  emit Progress(100.0, QStringLiteral("安装完成"),
                QStringLiteral("正在收尾"), done);
  emit Done(true, QString());
}

bool InstallThread::ExtractEntry(QDataStream& stream,
                                 QFile& file,
                                 const QString& targetDir,
                                 qint64* done,
                                 qint64 total) {
  quint32 name_len = 0;
  quint64 raw_size = 0;
  quint32 chunk_size = 0;
  quint32 chunk_count = 0;
  stream >> name_len >> raw_size >> chunk_size >> chunk_count;
  Q_UNUSED(raw_size);
  Q_UNUSED(chunk_size);
  if (stream.status() != QDataStream::Ok || name_len == 0 || name_len > 4096 ||
      chunk_count == 0 || chunk_count > 1024) {
    return false;
  }

  QString name = QString::fromUtf8(file.read(name_len));
  if (name.isEmpty() || name.contains(QLatin1String("..")) ||
      QDir::isAbsolutePath(name)) {
    return false;
  }

  const QString out_path = targetDir + QLatin1Char('/') + name;
  QDir().mkpath(QFileInfo(out_path).absolutePath());

  QFile out(out_path);
  // Truncate: a previous run may have left a partial file of the same name.
  if (!out.open(QIODevice::WriteOnly | QIODevice::Truncate)) {
    emit Log(QStringLiteral("写入失败：%1").arg(name));
    return false;
  }

  for (quint32 i = 0; i < chunk_count; ++i) {
    if (cancelled_.load()) {
      out.close();
      return false;
    }
    quint8 method = 0;
    quint32 stored_size = 0;
    quint32 raw_chunk = 0;
    stream >> method >> stored_size >> raw_chunk;
    if (stream.status() != QDataStream::Ok || stored_size > (64u << 20)) {
      out.close();
      return false;
    }
    const QByteArray blob = file.read(stored_size);
    if (blob.size() != static_cast<int>(stored_size)) {
      out.close();
      return false;
    }

    QByteArray data;
    if (method == 1) {
      data = qUncompress(blob);
      if (data.isEmpty() && raw_chunk != 0) {
        out.close();
        return false;
      }
    } else {
      data = blob;
    }
    if (out.write(data) != data.size()) {
      out.close();
      return false;
    }
    *done += data.size();
  }
  out.close();

  const double percent =
      total > 0 ? qBound(0.0, 100.0 * static_cast<double>(*done) / total, 100.0)
                : 0.0;
  emit Progress(percent, QStringLiteral("正在安装文件"), name, *done);
  return true;
}

bool InstallThread::WriteLauncherExtras(const QString& targetDir, QString* error) {
  const QString exe = targetDir + QStringLiteral("/SlxBrw.exe");

  // Uninstaller: a batch file that removes the shortcuts and the install
  // directory. Written in the local 8-bit encoding so Chinese text renders in
  // the console of a zh-CN Windows.
  const QString uninstall_path =
      targetDir + QStringLiteral("/卸载 Slexion Browser.cmd");
  QFile uninstall(uninstall_path);
  if (uninstall.open(QIODevice::WriteOnly | QIODevice::Truncate)) {
    const QString script =
        QStringLiteral(
            "@echo off\r\n"
            "chcp 936 >nul\r\n"
            "echo 正在卸载 Slexion Browser...\r\n"
            "taskkill /f /im SlxBrw.exe >nul 2>&1\r\n"
            "del /f /q \"%USERPROFILE%\\Desktop\\Slexion Browser.lnk\" >nul 2>&1\r\n"
            "del /f /q \"%APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\"
            "Slexion Browser.lnk\" >nul 2>&1\r\n"
            "cd /d \"%TEMP%\"\r\n"
            "rmdir /s /q \"%1\"\r\n"
            "echo 已卸载。\r\n")
            .arg(NativePath(targetDir));
    uninstall.write(script.toLocal8Bit());
    uninstall.close();
  }

  // Shortcuts.
  const QString desktop =
      QStandardPaths::writableLocation(QStandardPaths::DesktopLocation);
  if (!desktop.isEmpty()) {
    const bool ok =
        CreateShortcut(desktop + QStringLiteral("/Slexion Browser.lnk"), exe,
                       targetDir);
    emit Log(QStringLiteral("桌面快捷方式：%1")
                 .arg(ok ? QStringLiteral("已创建") : QStringLiteral("创建失败")));
  } else {
    emit Log(QStringLiteral("桌面快捷方式：未找到桌面目录，已跳过"));
  }
  const QString programs =
      QStandardPaths::writableLocation(QStandardPaths::ApplicationsLocation);
  if (!programs.isEmpty()) {
    const bool ok = CreateShortcut(
        programs + QStringLiteral("/Slexion Browser.lnk"), exe, targetDir);
    emit Log(QStringLiteral("开始菜单快捷方式：%1")
                 .arg(ok ? QStringLiteral("已创建") : QStringLiteral("创建失败")));
  } else {
    emit Log(QStringLiteral("开始菜单快捷方式：未找到开始菜单目录，已跳过"));
  }

  // Simple marker so a future updater can tell what produced this tree.
  QFile marker(targetDir + QStringLiteral("/install_info.txt"));
  if (marker.open(QIODevice::WriteOnly | QIODevice::Truncate)) {
    marker.write(QStringLiteral("Slexion Browser\ninstalled-at=%1\n")
                     .arg(QDateTime::currentDateTime().toString(Qt::ISODate))
                     .toUtf8());
    marker.close();
  }

  Q_UNUSED(error);
  return true;
}

Installer::Installer(QObject* parent) : QObject(parent) {
  target_dir_ = defaultDir();
  status_ = QStringLiteral("准备就绪");
  detail_ = QStringLiteral("点击「开始安装」将 Slexion Browser 部署到本机");
  QStringList boot;
  boot << QStringLiteral("SLEXION BROWSER INSTALLER 1.0")
       << QStringLiteral("模式: 离线安装 (内嵌负载)")
       << QStringLiteral("目标: ") + target_dir_
       << QStringLiteral("负载: 内嵌 175 MiB / 28 个文件")
       << QStringLiteral("等待开始安装...");
  log_ = boot.join(QChar(0x0A)) + QChar(0x0A);
  qInfo("boot log lines=%d chars=%d", boot.size(), int(log_.size()));
}

Installer::~Installer() {
  if (thread_) {
    thread_->RequestCancel();
    thread_->wait(5000);
  }
}

QString Installer::defaultDir() const {
  QString base =
      QStandardPaths::writableLocation(QStandardPaths::GenericDataLocation);
  if (base.isEmpty()) {
    base = QDir::homePath() + QStringLiteral("/AppData/Local");
  }
  return base + QStringLiteral("/SlexionBrowser");
}

void Installer::setTargetDir(const QString& dir) {
  QString cleaned = dir.trimmed();
  if (cleaned.isEmpty() || cleaned == target_dir_) {
    return;
  }
  target_dir_ = cleaned;
  emit targetDirChanged();
}

void Installer::Start() {
  if (installing_) {
    return;
  }
  error_.clear();
  finished_ = false;
  progress_ = 0.0;
  speed_ = 0.0;
  log_.clear();
  emit logTextChanged();
  installing_ = true;
  status_ = QStringLiteral("正在解压");
  detail_ = QStringLiteral("初始化");
  started_at_ms_ = QDateTime::currentMSecsSinceEpoch();
  emit stateChanged();
  emit progressChanged();

  thread_ = new InstallThread(QCoreApplication::applicationFilePath(),
                              target_dir_, this);
  connect(thread_, &InstallThread::Progress, this, &Installer::OnProgress);
  connect(thread_, &InstallThread::Log, this, &Installer::OnLog);
  connect(thread_, &InstallThread::Done, this, &Installer::OnDone);
  connect(thread_, &QThread::finished, thread_, &QObject::deleteLater);
  thread_->start();
}

void Installer::Cancel() {
  if (thread_) {
    thread_->RequestCancel();
    status_ = QStringLiteral("正在取消");
    emit progressChanged();
  }
}

void Installer::OnProgress(double percent,
                           const QString& status,
                           const QString& detail,
                           qint64 bytes_written) {
  progress_ = percent;
  if (!status.isEmpty()) {
    status_ = status;
  }
  detail_ = detail;
  const qint64 elapsed = QDateTime::currentMSecsSinceEpoch() - started_at_ms_;
  if (elapsed > 400 && bytes_written > 0) {
    speed_ = static_cast<double>(bytes_written) / 1048576.0 /
             (static_cast<double>(elapsed) / 1000.0);
  }
  emit progressChanged();
}

void Installer::OnLog(const QString& line) {
  log_ += line + QLatin1Char('\n');
  if (log_.size() > 8000) {
    log_ = log_.right(6000);
  }
  emit logTextChanged();
}

void Installer::OnDone(bool ok, const QString& error) {
  installing_ = false;
  finished_ = ok;
  thread_ = nullptr;
  if (ok) {
    progress_ = 100.0;
    status_ = QStringLiteral("安装完成");
    detail_ = target_dir_;
    OnLog(QStringLiteral("已安装到 %1").arg(target_dir_));
  } else {
    error_ = error;
    status_ = QStringLiteral("安装失败");
    OnLog(QStringLiteral("错误：%1").arg(error));
  }
  emit stateChanged();
  emit progressChanged();
}

void Installer::LaunchBrowser() {
  const QString exe = target_dir_ + QStringLiteral("/SlxBrw.exe");
  if (!QFileInfo::exists(exe)) {
    error_ = QStringLiteral("未找到 SlxBrw.exe");
    emit stateChanged();
    return;
  }
  QProcess::startDetached(exe, QStringList(), target_dir_);
}

void Installer::Quit() {
  if (thread_) {
    thread_->RequestCancel();
    thread_->wait(3000);
  }
  QCoreApplication::quit();
}
