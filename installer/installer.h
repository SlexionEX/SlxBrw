#ifndef SLX_INSTALLER_H_
#define SLX_INSTALLER_H_

#include <QObject>
#include <QString>
#include <QThread>

#include <atomic>

// One extraction pass over the payload that is appended to this executable.
// Lives on a worker thread so the QML animation never stalls while ~175 MiB
// of compressed data is inflated and written.
class InstallThread : public QThread {
  Q_OBJECT
 public:
  InstallThread(QString exePath, QString targetDir, QObject* parent = nullptr);

  void RequestCancel() { cancelled_.store(true); }

 signals:
  void Progress(double percent,
                const QString& status,
                const QString& detail,
                qint64 bytes_written);
  void Log(const QString& line);
  void Done(bool ok, const QString& error);

 protected:
  void run() override;

 private:
  bool ExtractEntry(class QDataStream& stream, class QFile& file,
                    const QString& targetDir, qint64* done, qint64 total);
  bool WriteLauncherExtras(const QString& targetDir, QString* error);

  QString exe_path_;
  QString target_dir_;
  std::atomic<bool> cancelled_{false};
};

// Thin QML facade: owns the thread, exposes install state as properties.
class Installer : public QObject {
  Q_OBJECT
  Q_PROPERTY(QString targetDir READ targetDir WRITE setTargetDir NOTIFY
                 targetDirChanged)
  Q_PROPERTY(QString defaultDir READ defaultDir CONSTANT)
  Q_PROPERTY(bool installing READ installing NOTIFY stateChanged)
  Q_PROPERTY(bool finished READ finished NOTIFY stateChanged)
  Q_PROPERTY(double progress READ progress NOTIFY progressChanged)
  Q_PROPERTY(QString statusText READ statusText NOTIFY progressChanged)
  Q_PROPERTY(QString detailText READ detailText NOTIFY progressChanged)
  Q_PROPERTY(QString errorText READ errorText NOTIFY stateChanged)
  Q_PROPERTY(QString logText READ logText NOTIFY logTextChanged)
  Q_PROPERTY(double speedMbs READ speedMbs NOTIFY progressChanged)

 public:
  explicit Installer(QObject* parent = nullptr);
  ~Installer() override;

  QString targetDir() const { return target_dir_; }
  void setTargetDir(const QString& dir);
  QString defaultDir() const;
  bool installing() const { return installing_; }
  bool finished() const { return finished_; }
  double progress() const { return progress_; }
  QString statusText() const { return status_; }
  QString detailText() const { return detail_; }
  QString errorText() const { return error_; }
  QString logText() const { return log_; }
  double speedMbs() const { return speed_; }

  Q_INVOKABLE void Start();
  Q_INVOKABLE void Cancel();
  Q_INVOKABLE void LaunchBrowser();
  Q_INVOKABLE void Quit();

 signals:
  void targetDirChanged();
  void stateChanged();
  void progressChanged();
  void logTextChanged();

 private:
  void OnProgress(double percent,
                  const QString& status,
                  const QString& detail,
                  qint64 bytes_written);
  void OnLog(const QString& line);
  void OnDone(bool ok, const QString& error);

  QString target_dir_;
  QString status_;
  QString detail_;
  QString error_;
  QString log_;
  double progress_ = 0.0;
  double speed_ = 0.0;
  bool installing_ = false;
  bool finished_ = false;
  InstallThread* thread_ = nullptr;
  qint64 started_at_ms_ = 0;
};

#endif  // SLX_INSTALLER_H_
