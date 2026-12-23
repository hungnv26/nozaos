// nozaos-webapp: one web site in a window of its own, as if it were an
// installed app.
//
//     nozaos-webapp --id zalo --name "Zalo" --url https://chat.zalo.me
//
// Each web app (each --id) keeps its own cookies and storage, has its own
// icon on the taskbar and runs once: starting it again brings its window to
// the front. README.md has the whole list of what it does.
#include "notifier.h"
#include "window.h"

#include <KLocalizedString>

#include <QApplication>
#include <QCommandLineParser>
#include <QDir>
#include <QFile>
#include <QLocalServer>
#include <QLocalSocket>
#include <QLocale>
#include <QMessageBox>
#include <QRegularExpression>
#include <QStandardPaths>
#include <QTextStream>
#include <QWebEngineNotification>
#include <QWebEngineProfile>
#include <QWebEngineProfileBuilder>

#include <memory>

using namespace Qt::StringLiterals;

namespace
{
void nameTheProgram()
{
    QCoreApplication::setApplicationName(u"nozaos-webapp"_s);
    QCoreApplication::setApplicationVersion(QStringLiteral(NOZAOS_WEBAPP_VERSION));
    KLocalizedString::setApplicationDomain("nozaos-webapp");
}

// Reads the command line. Needs no screen, so that --help and --version
// work anywhere. Leaves through exit() for those two and for an option it
// does not know; returns a message when what was asked for cannot be done.
QString readCommandLine(const QStringList &arguments, Options &options)
{
    QCommandLineParser parser;
    parser.setApplicationDescription(i18n("Shows a web site in a window of its own, like an installed app."));
    parser.addHelpOption();
    parser.addVersionOption();
    const QCommandLineOption id(u"id"_s,
                                i18n("Short name of the web app: small letters, digits and hyphens. Each one keeps its own sign-in."),
                                u"id"_s);
    const QCommandLineOption name(u"name"_s, i18n("Name shown in the title bar and on notifications."), u"name"_s);
    const QCommandLineOption url(u"url"_s, i18n("Address the web app opens. Must start with https://."), u"address"_s);
    const QCommandLineOption icon(u"icon"_s, i18n("Icon name or picture file. Without it, the site's own icon is used."), u"icon"_s);
    const QCommandLineOption userAgent(u"user-agent"_s,
                                       i18n("What the web app tells sites it is, for a site that refuses the usual answer."),
                                       u"text"_s);
    const QCommandLineOption allowHttp(u"allow-http"_s, i18n("Accept an address that starts with http://, which is not private."));
    const QCommandLineOption allowLocation(u"allow-location"_s, i18n("Let the site ask where you are. Without this it is always refused."));
    const QCommandLineOption inside(u"inside"_s,
                                    i18n("Another site whose links also stay in the window. Can be given more than once."),
                                    u"site"_s);
    parser.addOptions({id, name, url, icon, userAgent, allowHttp, allowLocation, inside});
    parser.process(arguments);

    options.id = parser.value(id);
    options.name = parser.value(name).trimmed();
    options.icon = parser.value(icon);
    options.userAgent = parser.value(userAgent).trimmed();
    options.allowHttp = parser.isSet(allowHttp);
    options.allowLocation = parser.isSet(allowLocation);
    options.inside = parser.values(inside);

    // The id becomes part of file names: nothing but these characters.
    static const QRegularExpression plain(u"^[a-z0-9][a-z0-9-]{0,62}$"_s);
    if (!plain.match(options.id).hasMatch()) {
        return i18n("Give the web app a short name with --id: small letters, digits and hyphens only.");
    }
    if (!parser.positionalArguments().isEmpty()) {
        return i18n("The address goes after --url.");
    }
    options.url = QUrl(parser.value(url).trimmed(), QUrl::StrictMode);
    const QString scheme = options.url.scheme();
    if (!options.url.isValid() || options.url.host().isEmpty() || !options.url.userInfo().isEmpty()
        || (scheme != u"https" && scheme != u"http")) {
        return i18n("Give the address of the web site with --url, for example https://example.com.");
    }
    if (scheme == u"http" && !options.allowHttp) {
        return i18n("This address starts with http://, so others on the network could read what you send. Use https://, or add --allow-http.");
    }
    if (options.name.isEmpty()) {
        options.name = options.url.host();
    }
    return QString();
}

// Where a running web app listens for "come to the front".
QString doorOf(const Options &options)
{
    QString folder = QStandardPaths::writableLocation(QStandardPaths::RuntimeLocation);
    if (folder.isEmpty()) {
        folder = options.dataFolder();
    }
    return folder + u'/' + options.launcher() + u".socket"_s;
}

// If this web app is running already, tells it to come to the front.
bool alreadyRunning(const Options &options, const QByteArray &activationToken)
{
    QLocalSocket door;
    door.connectToServer(doorOf(options));
    if (!door.waitForConnected(1000)) {
        return false;
    }
    door.write(activationToken + '\n');
    door.waitForBytesWritten(1000);
    door.disconnectFromServer();
    if (door.state() != QLocalSocket::UnconnectedState) {
        door.waitForDisconnected(1000);
    }
    return true;
}

// QTWEBENGINE_CHROMIUM_FLAGS hands switches to the web engine. The few that
// help when a graphics card misbehaves are let through; anything else is
// dropped, because some switches there turn the web's safety rules off.
void keepHarmlessSwitches()
{
    static const QStringList harmless{
        u"--disable-gpu"_s,
        u"--disable-gpu-compositing"_s,
        u"--disable-gpu-rasterization"_s,
        u"--enable-gpu-rasterization"_s,
        u"--ignore-gpu-blocklist"_s,
        u"--use-gl"_s,
        u"--use-angle"_s,
        u"--force-device-scale-factor"_s,
    };
    if (!qEnvironmentVariableIsSet("QTWEBENGINE_CHROMIUM_FLAGS")) {
        return;
    }
    QStringList kept;
    const QStringList given = qEnvironmentVariable("QTWEBENGINE_CHROMIUM_FLAGS").split(u' ', Qt::SkipEmptyParts);
    for (const QString &one : given) {
        if (harmless.contains(one.section(u'=', 0, 0))) {
            kept.append(one);
        }
    }
    qputenv("QTWEBENGINE_CHROMIUM_FLAGS", kept.join(u' ').toUtf8());
}

// The languages the desktop is set to, the way sites are told about them.
QString languages()
{
    static const QRegularExpression simple(u"^[A-Za-z]{2,3}(-[A-Za-z]{2})?$"_s);
    QStringList list;
    const QStringList wanted = QLocale().uiLanguages() + QStringList{u"en"_s};
    for (const QString &language : wanted) {
        if (simple.match(language).hasMatch() && !list.contains(language)) {
            list.append(language);
        }
    }
    return list.join(u',');
}
}

int main(int argc, char **argv)
{
    // The desktop's proof that the person started us; passed on to a web app
    // that is running already, or used by Qt for the first window.
    const QByteArray activationToken = qgetenv("XDG_ACTIVATION_TOKEN");

    // Never a door into the signed-in pages for other programs, and never
    // without the web engine's sandbox, whatever the surroundings say.
    qunsetenv("QTWEBENGINE_REMOTE_DEBUGGING");
    qunsetenv("QTWEBENGINE_DISABLE_SANDBOX");
    keepHarmlessSwitches();

    QStringList arguments;
    for (int i = 0; i < argc; ++i) {
        arguments.append(QString::fromLocal8Bit(argv[i]));
    }

    Options options;
    QString problem;
    {
        int count = argc;
        QCoreApplication reader(count, argv);
        nameTheProgram();
        problem = readCommandLine(arguments, options);
        if (problem.isEmpty() && alreadyRunning(options, activationToken)) {
            return 0;
        }
        if (!problem.isEmpty()) {
            QTextStream(stderr) << problem << Qt::endl;
            // With no screen to show it on, the line above is all there is.
            if (qEnvironmentVariableIsEmpty("WAYLAND_DISPLAY") && qEnvironmentVariableIsEmpty("DISPLAY")) {
                return 2;
            }
        }
    }

    // The web engine reads the program's command line too, and has switches
    // of its own there (one turns the sandbox off, one opens a debugging
    // port). It gets the program's name and nothing else.
    static int one = 1;
    static char *nameOnly[] = {argv[0], nullptr};
    QApplication app(one, nameOnly);
    nameTheProgram();
    // What the window's title ends with, and what the desktop knows the
    // window by: the taskbar files it under the menu entry of the same name.
    QGuiApplication::setApplicationDisplayName(options.name);
    QGuiApplication::setDesktopFileName(options.launcher());

    if (!problem.isEmpty()) {
        // Started from the menu, nobody sees the terminal.
        QMessageBox::critical(nullptr, QString(), problem);
        return 2;
    }

    QDir().mkpath(options.dataFolder());
    QFile::setPermissions(options.dataFolder(), QFileDevice::ReadOwner | QFileDevice::WriteOwner | QFileDevice::ExeOwner);

    // This web app's own cookies, storage and answers to "Allow…?", kept on
    // disk so that a sign-in is still there after a restart.
    QWebEngineProfileBuilder builder;
    builder.setPersistentStoragePath(options.dataFolder() + u"/profile"_s)
        .setCachePath(options.cacheFolder())
        .setHttpCacheType(QWebEngineProfile::DiskHttpCache)
        .setPersistentCookiesPolicy(QWebEngineProfile::ForcePersistentCookies)
        .setPersistentPermissionsPolicy(QWebEngineProfile::PersistentPermissionsPolicy::StoreOnDisk);
    const std::unique_ptr<QWebEngineProfile> owned(builder.createProfile(options.launcher()));
    if (!owned) {
        return 1;
    }
    QWebEngineProfile &profile = *owned;
    profile.setHttpAcceptLanguage(languages());
    if (!options.userAgent.isEmpty()) {
        profile.setHttpUserAgent(options.userAgent);
    }

    int result = 0;
    {
        // In a block of its own: the notifications, the window and its page
        // must be gone before the profile is.
        Notifier notifier(options.name, options.launcher(), options.icon.isEmpty() ? u"applications-internet"_s : options.icon);
        profile.setNotificationPresenter([&notifier](std::unique_ptr<QWebEngineNotification> notification) {
            notifier.showFromSite(std::move(notification));
        });
        Window window(options, &profile, &notifier);
        QObject::connect(&profile, &QWebEngineProfile::downloadRequested, &window, &Window::onDownload);
        QObject::connect(&notifier, &Notifier::windowWanted, &window, &Window::comeToFront);

        // Started a second time: the first one comes to the front.
        QLocalServer door;
        door.setSocketOptions(QLocalServer::UserAccessOption);
        QLocalServer::removeServer(doorOf(options));
        door.listen(doorOf(options));
        QObject::connect(&door, &QLocalServer::newConnection, &window, [&door, &window]() {
            while (QLocalSocket *caller = door.nextPendingConnection()) {
                QObject::connect(caller, &QLocalSocket::disconnected, caller, &QObject::deleteLater);
                const auto answer = [caller, &window]() {
                    if (caller->canReadLine()) {
                        window.comeToFront(QString::fromUtf8(caller->readLine(4096)).trimmed());
                    }
                };
                QObject::connect(caller, &QLocalSocket::readyRead, &window, answer);
                answer();
            }
        });

        window.show();
        result = app.exec();
        profile.setNotificationPresenter(nullptr);
    }
    return result;
}
