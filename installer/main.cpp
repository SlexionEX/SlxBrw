#include <QGuiApplication>
#include <QIcon>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QDir>
#include <QFile>
#include <QDateTime>
#include <QTimer>
#include <QSurfaceFormat>
#include <QQuickWindow>
#include <QRegion>
#include <QImage>

#include <windows.h>
#include <objbase.h>

#include "installer.h"

namespace {

// A windowed build has no console, so QML warnings would vanish. Keep them in
// %TEMP%/slxsetup.log - it is the only way to diagnose a load failure on a
// machine we cannot attach a debugger to.
void LogHandler(QtMsgType type,
                const QMessageLogContext& context,
                const QString& message) {
  const QString line = QStringLiteral("[%1] %2 (%3:%4)\n")
                           .arg(QDateTime::currentDateTime().toString(
                               QStringLiteral("HH:mm:ss.zzz")))
                           .arg(message)
                           .arg(context.file ? context.file : "?")
                           .arg(context.line);
  QFile file(QDir::temp().filePath(QStringLiteral("slxsetup.log")));
  if (file.open(QIODevice::WriteOnly | QIODevice::Append)) {
    file.write(line.toUtf8());
  }
  OutputDebugStringW(reinterpret_cast<const wchar_t*>(line.utf16()));
  Q_UNUSED(type);
}

// Border radius of the frameless window, in device independent pixels.
constexpr int kWindowRadius = 10;

// Rounded clip region. Only used as a fallback when the platform refuses to
// give the window an alpha channel: a 1-bit region has no antialiasing, but a
// hard-stepped round corner still beats a square one.
QRegion RoundedRegion(const QRect& rect, int radius) {
  const int d = radius * 2;
  QRegion region(rect.adjusted(radius, 0, -radius, 0));
  region += QRegion(rect.adjusted(0, radius, 0, -radius));
  region += QRegion(rect.left(), rect.top(), d, d, QRegion::Ellipse);
  region += QRegion(rect.right() - d + 1, rect.top(), d, d, QRegion::Ellipse);
  region += QRegion(rect.left(), rect.bottom() - d + 1, d, d, QRegion::Ellipse);
  region += QRegion(rect.right() - d + 1, rect.bottom() - d + 1, d, d,
                    QRegion::Ellipse);
  return region;
}

}  // namespace

int main(int argc, char* argv[]) {
  qInstallMessageHandler(LogHandler);

  // 4x MSAA on the swap chain: the window is translucent and clipped only by
  // what QML draws, so the rounded corners are geometry edges that need
  // multisampling to look smooth. Region clipping (SetWindowRgn) cannot do this
  // because it is a 1-bit mask.
  QSurfaceFormat format;
  format.setSamples(4);
  format.setAlphaBufferSize(8);
  QSurfaceFormat::setDefaultFormat(format);

  // Setting a transparent QQuickWindow colour is NOT enough on its own: the
  // window is created without an alpha channel unless this is opted into before
  // the first QQuickWindow exists. Without it Windows composites the surface as
  // opaque and the transparent corners render solid black, i.e. square corners.
  QQuickWindow::setDefaultAlphaBuffer(true);

  QGuiApplication app(argc, argv);
  app.setApplicationName(QStringLiteral("Slexion Browser"));
  app.setApplicationDisplayName(QStringLiteral("Slexion Browser 安装程序"));
  app.setOrganizationName(QStringLiteral("Slexion"));
  app.setWindowIcon(QIcon(QStringLiteral(":/qt/qml/SlxSetup/app.ico")));

  // IShellLink (desktop / start menu shortcuts) needs a COM apartment.
  const HRESULT com = CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED);

  Installer installer;
  QQmlApplicationEngine engine;
  engine.rootContext()->setContextProperty(QStringLiteral("installer"),
                                           &installer);
  QObject::connect(
      &engine, &QQmlApplicationEngine::objectCreationFailed, &app,
      []() { QCoreApplication::exit(-1); }, Qt::QueuedConnection);
  engine.loadFromModule("SlxSetup", "Main");

  // Verify that the surface really got an alpha channel. On a driver or desktop
  // without DWM composition the request is silently dropped; in that case fall
  // back to a rounded window region so the shape is still round, accepting the
  // hard (un-antialiased) edge.
  if (!engine.rootObjects().isEmpty()) {
    if (auto* window =
            qobject_cast<QQuickWindow*>(engine.rootObjects().constFirst())) {
      const QSurfaceFormat actual = window->format();
      qInfo("window surface: alphaBuffer=%d samples=%d backend=%s",
            actual.alphaBufferSize(), actual.samples(),
            qPrintable(QQuickWindow::sceneGraphBackend()));

      if (actual.alphaBufferSize() <= 0) {
        qWarning("no alpha channel available; using region mask for corners");
        auto applyMask = [window]() {
          window->setMask(RoundedRegion(
              QRect(0, 0, window->width(), window->height()), kWindowRadius));
        };
        QObject::connect(window, &QWindow::widthChanged, window, applyMask);
        QObject::connect(window, &QWindow::heightChanged, window, applyMask);
        applyMask();
      }

      // Diagnostic hook: render the window surface (with alpha) to a PNG so the
      // corner pixels can be inspected without relying on screen capture.
      if (qEnvironmentVariableIsSet("SLX_GRAB")) {
        QTimer::singleShot(1500, window, [window]() {
          const QImage shot = window->grabWindow();
          const QString path = QDir::temp().filePath(QStringLiteral("slxwin.png"));
          shot.save(path);
          qInfo("grabbed %dx%d -> %s", shot.width(), shot.height(),
                qPrintable(path));
        });
      }
    }
  }

  // "--auto" starts the install without a click. Useful for scripted deployment
  // and for verifying the payload on a machine nobody is sitting in front of.
  if (app.arguments().contains(QStringLiteral("--auto"))) {
    QTimer::singleShot(500, &installer, &Installer::Start);
  }

  const int code = app.exec();
  if (SUCCEEDED(com)) {
    CoUninitialize();
  }
  return code;
}
