#include "window.h"

#include "notifier.h"
#include "site.h"

#include <KLocalizedString>

#include <QAbstractListModel>
#include <QApplication>
#include <QClipboard>
#include <QCloseEvent>
#include <QContextMenuEvent>
#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusPendingCallWatcher>
#include <QDesktopServices>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QIcon>
#include <QInputDialog>
#include <QMenu>
#include <QMessageBox>
#include <QPushButton>
#include <QSaveFile>
#include <QSettings>
#include <QShortcut>
#include <QStandardPaths>
#include <QTimer>
#include <QWebEngineContextMenuRequest>
#include <QWebEngineDesktopMediaRequest>
#include <QWebEngineDownloadRequest>
#include <QWebEngineFullScreenRequest>
#include <QWebEngineHistory>
#include <QWebEngineNewWindowRequest>
#include <QWebEngineProfile>
#include <QWebEngineSettings>

using namespace Qt::StringLiterals;

namespace
{
bool isWeb(const QUrl &url)
{
    return url.scheme() == u"https" || url.scheme() == u"http";
}

QWidget *windowOf(QWebEnginePage *page)
{
    QWebEngineView *view = QWebEngineView::forPage(page);
    return view ? view->window() : nullptr;
}

// A name in the folder that no file has yet: "report.pdf", "report (1).pdf".
QString freeName(const QString &folder, const QString &wanted)
{
    QString name = QFileInfo(wanted).fileName();
    if (name.isEmpty()) {
        name = u"download"_s;
    }
    const QDir dir(folder);
    if (!dir.exists(name)) {
        return name;
    }
    const QFileInfo parts(name);
    const QString end = parts.suffix().isEmpty() ? QString() : u'.' + parts.suffix();
    for (int number = 1; number < 10000; ++number) {
        const QString next = u"%1 (%2)%3"_s.arg(parts.completeBaseName()).arg(number).arg(end);
        if (!dir.exists(next)) {
            return next;
        }
    }
    return name;
}

// Opens the folder of a file in Files, with the file selected.
void showInFolder(const QString &file)
{
    QDBusMessage call = QDBusMessage::createMethodCall(u"org.freedesktop.FileManager1"_s,
                                                       u"/org/freedesktop/FileManager1"_s,
                                                       u"org.freedesktop.FileManager1"_s,
                                                       u"ShowItems"_s);
    call.setArguments({QStringList{QUrl::fromLocalFile(file).toString()}, QString()});
    auto *watcher = new QDBusPendingCallWatcher(QDBusConnection::sessionBus().asyncCall(call), qApp);
    QObject::connect(watcher, &QDBusPendingCallWatcher::finished, qApp, [file](QDBusPendingCallWatcher *finished) {
        finished->deleteLater();
        if (finished->isError()) {
            QDesktopServices::openUrl(QUrl::fromLocalFile(QFileInfo(file).absolutePath()));
        }
    });
}

const qreal ZOOMS[] = {0.5, 0.67, 0.75, 0.8, 0.9, 1.0, 1.1, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0};
const int ZOOM_COUNT = int(sizeof(ZOOMS) / sizeof(ZOOMS[0]));
}

QString Options::launcher() const
{
    return u"nozaos-webapp-"_s + id;
}

QString Options::dataFolder() const
{
    return QStandardPaths::writableLocation(QStandardPaths::GenericDataLocation) + u"/nozaos-webapps/"_s + id;
}

QString Options::cacheFolder() const
{
    return QStandardPaths::writableLocation(QStandardPaths::GenericCacheLocation) + u"/nozaos-webapps/"_s + id;
}

// ---------------------------------------------------------------- the page

Page::Page(QWebEngineProfile *profile, const Options &options, QObject *parent)
    : QWebEnginePage(profile, parent)
{
    m_sites.append(siteOf(options.url));
    for (const QString &also : options.inside) {
        m_sites.append(siteOfHost(also));
    }
    connect(this, &QWebEnginePage::newWindowRequested, this, &Page::onNewWindow);
}

bool Page::isHome(const QUrl &url) const
{
    return siteOf(url) == m_sites.constFirst();
}

bool Page::staysInside(const QUrl &address) const
{
    const QString site = siteOf(address);
    // The page being shown counts too: a sign-in page on another site, reached
    // through the web app, must be able to follow its own links.
    return site.isEmpty() || m_sites.contains(site) || site == siteOf(url());
}

void Page::openOutside(const QUrl &url)
{
    // Only what a browser or a mail program opens; never a file or a program.
    static const QStringList allowed{u"https"_s, u"http"_s, u"mailto"_s, u"tel"_s};
    if (url.isValid() && allowed.contains(url.scheme())) {
        QDesktopServices::openUrl(url);
    }
}

bool Page::acceptNavigationRequest(const QUrl &url, NavigationType type, bool isMainFrame)
{
    // A click on a link that leaves the site goes to the browser. Everything
    // else stays: the site's own links, and the hops a site makes by itself
    // (signing in often passes through another site and comes back).
    if (isMainFrame && type == NavigationTypeLinkClicked && isWeb(url) && !staysInside(url)) {
        openOutside(url);
        return false;
    }
    return QWebEnginePage::acceptNavigationRequest(url, type, isMainFrame);
}

void Page::onNewWindow(QWebEngineNewWindowRequest &request)
{
    // There is one window. A page that opens windows by itself, without a
    // click, gets none.
    if (!request.isUserInitiated()) {
        return;
    }
    const QUrl url = request.requestedUrl();
    if (isWeb(url) && staysInside(url)) {
        // The site's own link "in a new tab": here it has only this window.
        QTimer::singleShot(0, this, [this, url]() {
            load(url);
        });
        return;
    }
    openOutside(url);
}

// The page's own message boxes, with the site's name as the title and the
// message shown exactly as written.
void Page::javaScriptAlert(const QUrl &origin, const QString &message)
{
    QMessageBox box(QMessageBox::NoIcon, origin.host(), message, QMessageBox::Ok, windowOf(this));
    box.setTextFormat(Qt::PlainText);
    box.exec();
}

bool Page::javaScriptConfirm(const QUrl &origin, const QString &message)
{
    QMessageBox box(QMessageBox::NoIcon, origin.host(), message, QMessageBox::Ok | QMessageBox::Cancel, windowOf(this));
    box.setTextFormat(Qt::PlainText);
    return box.exec() == QMessageBox::Ok;
}

bool Page::javaScriptPrompt(const QUrl &origin, const QString &message, const QString &defaultValue, QString *result)
{
    bool ok = false;
    const QString label = Qt::mightBeRichText(message) ? message.toHtmlEscaped() : message;
    const QString text = QInputDialog::getText(windowOf(this), origin.host(), label, QLineEdit::Normal, defaultValue, &ok);
    if (ok && result) {
        *result = text;
    }
    return ok;
}

// ---------------------------------------------------------------- the view

void View::contextMenuEvent(QContextMenuEvent *event)
{
    auto *web = qobject_cast<Page *>(page());
    QWebEngineContextMenuRequest *asked = lastContextMenuRequest();
    if (!web || !asked) {
        return;
    }
    auto *menu = new QMenu(this);
    menu->setAttribute(Qt::WA_DeleteOnClose);
    const auto add = [this, menu](const char *icon, const QString &text, std::function<void()> what) {
        QAction *action = menu->addAction(QIcon::fromTheme(QLatin1StringView(icon)), text);
        connect(action, &QAction::triggered, this, what);
        return action;
    };
    const auto does = [web](QWebEnginePage::WebAction action) {
        return [web, action]() {
            web->triggerAction(action);
        };
    };

    const QUrl link = asked->linkUrl();
    if (link.isValid() && !link.isEmpty()) {
        add("internet-web-browser", i18n("Open link in the browser"), [link]() {
            Page::openOutside(link);
        });
        if (isWeb(link)) {
            add("go-jump", i18n("Open link in this window"), [web, link]() {
                web->load(link);
            });
        }
        add("edit-copy", i18n("Copy link"), [link]() {
            QGuiApplication::clipboard()->setText(link.toString(QUrl::FullyEncoded));
        });
        menu->addSeparator();
    }

    if (asked->mediaType() == QWebEngineContextMenuRequest::MediaTypeImage) {
        add("edit-copy", i18n("Copy image"), does(QWebEnginePage::CopyImageToClipboard));
        add("document-save", i18n("Save image"), does(QWebEnginePage::DownloadImageToDisk));
        menu->addSeparator();
    }

    const auto can = asked->editFlags();
    if (asked->isContentEditable()) {
        add("edit-cut", i18n("Cut"), does(QWebEnginePage::Cut))->setEnabled(can.testFlag(QWebEngineContextMenuRequest::CanCut));
        add("edit-copy", i18n("Copy"), does(QWebEnginePage::Copy))->setEnabled(can.testFlag(QWebEngineContextMenuRequest::CanCopy));
        add("edit-paste", i18n("Paste"), does(QWebEnginePage::Paste))->setEnabled(can.testFlag(QWebEngineContextMenuRequest::CanPaste));
        add("edit-select-all", i18n("Select all"), does(QWebEnginePage::SelectAll));
        menu->addSeparator();
    } else if (!asked->selectedText().isEmpty()) {
        add("edit-copy", i18n("Copy"), does(QWebEnginePage::Copy));
        menu->addSeparator();
    }

    add("go-previous", i18n("Back"), does(QWebEnginePage::Back))->setEnabled(web->history()->canGoBack());
    add("go-next", i18n("Forward"), does(QWebEnginePage::Forward))->setEnabled(web->history()->canGoForward());
    add("view-refresh", i18n("Reload"), does(QWebEnginePage::Reload));
    add("go-home", i18n("Start page"), [this]() {
        Q_EMIT startPageWanted();
    });
    menu->addSeparator();

    const QUrl here = web->url();
    add("internet-web-browser", i18n("Open this page in the browser"), [here]() {
        Page::openOutside(here);
    })->setEnabled(isWeb(here));
    add("edit-copy", i18n("Copy this page's address"), [here]() {
        QGuiApplication::clipboard()->setText(here.toString(QUrl::FullyEncoded));
    });
    menu->addSeparator();
    add("dialog-password", i18n("Ask about permissions again"), [this]() {
        Q_EMIT permissionsResetWanted();
    });

    menu->popup(event->globalPos());
}

// -------------------------------------------------------------- the window

Window::Window(const Options &options, QWebEngineProfile *profile, Notifier *notifier)
    : m_options(options)
    , m_notifier(notifier)
    , m_view(new View(this))
    , m_page(new Page(profile, options, m_view))
{
    m_view->setPage(m_page);
    setCentralWidget(m_view);

    QWebEngineSettings *settings = m_page->settings();
    // Videos and calls can fill the screen; a call can show the screen (the
    // person is asked first, see onPermission and onScreenShare).
    settings->setAttribute(QWebEngineSettings::FullScreenSupportEnabled, true);
    settings->setAttribute(QWebEngineSettings::ScreenCaptureEnabled, true);
    settings->setAttribute(QWebEngineSettings::ScrollAnimatorEnabled, true);
    // The larger of a site's icons, for the taskbar.
    settings->setAttribute(QWebEngineSettings::TouchIconsEnabled, true);

    // The icon: the one asked for; else the site's own, kept from an earlier
    // run, until the site sends its icon again.
    QIcon icon;
    if (!m_options.icon.isEmpty()) {
        icon = m_options.icon.contains(u'/') ? QIcon(m_options.icon) : QIcon::fromTheme(m_options.icon);
        m_ownIcon = !icon.isNull();
    }
    if (icon.isNull()) {
        const QString kept = m_options.dataFolder() + u"/icon.png"_s;
        icon = QFileInfo::exists(kept) ? QIcon(kept) : QIcon::fromTheme(u"applications-internet"_s);
    }
    QApplication::setWindowIcon(icon);

    connect(m_page, &QWebEnginePage::titleChanged, this, &Window::updateTitle);
    connect(m_page, &QWebEnginePage::urlChanged, this, &Window::updateTitle);
    connect(m_page, &QWebEnginePage::iconChanged, this, &Window::onIcon);
    connect(m_page, &QWebEnginePage::fullScreenRequested, this, &Window::onFullScreen);
    connect(m_page, &QWebEnginePage::permissionRequested, this, &Window::onPermission);
    connect(m_page, &QWebEnginePage::desktopMediaRequested, this, &Window::onScreenShare);
    connect(m_page, &QWebEnginePage::loadFinished, this, [this]() {
        // A new page may start at 100 %; the size the person chose stays.
        if (!qFuzzyCompare(m_view->zoomFactor(), m_zoom)) {
            m_view->setZoomFactor(m_zoom);
        }
    });
    connect(m_page, &QWebEnginePage::renderProcessTerminated, this, [this](QWebEnginePage::RenderProcessTerminationStatus status) {
        if (status == QWebEnginePage::NormalTerminationStatus) {
            return;
        }
        // Asked once the web engine is done telling us.
        QTimer::singleShot(0, this, [this]() {
            QMessageBox box(QMessageBox::Warning, QString(), i18n("This page stopped working."), QMessageBox::NoButton, this);
            QPushButton *reload = box.addButton(i18n("Reload"), QMessageBox::AcceptRole);
            box.addButton(i18n("Close"), QMessageBox::RejectRole);
            box.exec();
            if (box.clickedButton() == reload) {
                m_page->triggerAction(QWebEnginePage::Reload);
            } else {
                close();
            }
        });
    });
    connect(m_view, &View::startPageWanted, this, [this]() {
        m_page->load(m_options.url);
    });
    connect(m_view, &View::permissionsResetWanted, this, &Window::resetPermissions);

    addKeys();

    QSettings saved(m_options.dataFolder() + u"/window.ini"_s, QSettings::IniFormat);
    resize(1100, 760);
    restoreGeometry(saved.value(u"geometry"_s).toByteArray());
    m_zoom = qBound(ZOOMS[0], saved.value(u"zoom"_s, 1.0).toDouble(), ZOOMS[ZOOM_COUNT - 1]);
    m_view->setZoomFactor(m_zoom);

    updateTitle();
    m_page->load(m_options.url);
}

void Window::addKeys()
{
    const auto key = [this](const QKeySequence &keys, std::function<void()> what) {
        auto *shortcut = new QShortcut(keys, this);
        connect(shortcut, &QShortcut::activated, this, what);
    };
    const auto does = [this](QWebEnginePage::WebAction action) {
        return [this, action]() {
            m_page->triggerAction(action);
        };
    };
    key(Qt::CTRL | Qt::Key_R, does(QWebEnginePage::Reload));
    key(Qt::Key_F5, does(QWebEnginePage::Reload));
    key(Qt::ALT | Qt::Key_Left, does(QWebEnginePage::Back));
    key(Qt::ALT | Qt::Key_Right, does(QWebEnginePage::Forward));
    key(Qt::ALT | Qt::Key_Home, [this]() {
        m_page->load(m_options.url);
    });
    key(Qt::CTRL | Qt::Key_Plus, [this]() {
        zoomBy(1);
    });
    // The same key without Shift, which is how most people press "plus".
    key(Qt::CTRL | Qt::Key_Equal, [this]() {
        zoomBy(1);
    });
    key(Qt::CTRL | Qt::Key_Minus, [this]() {
        zoomBy(-1);
    });
    key(Qt::CTRL | Qt::Key_0, [this]() {
        setZoom(1.0);
    });
    key(Qt::Key_F11, [this]() {
        toggleFullScreen();
    });
    key(Qt::CTRL | Qt::Key_W, [this]() {
        close();
    });
    key(Qt::CTRL | Qt::Key_Q, [this]() {
        close();
    });
}

void Window::updateTitle()
{
    // Qt adds " — " and the web app's name by itself (the application's
    // display name, set in main.cpp), and shows the name alone for no title.
    QString title = m_page->title();
    const QUrl url = m_page->url();
    if (title == url.toString() || title == url.toDisplayString()) {
        title.clear();
    }
    // With no address bar, a page on another site (signing in through one,
    // say) carries that site's name in the title, so the person can tell
    // where they are typing.
    if (isWeb(url) && !m_page->isHome(url)) {
        title = title.isEmpty() ? url.host() : u"%1: %2"_s.arg(url.host(), title);
    }
    setWindowTitle(title);
}

void Window::onIcon(const QIcon &icon)
{
    if (m_ownIcon || icon.isNull() || !m_page->isHome(m_page->url())) {
        return;
    }
    QApplication::setWindowIcon(icon);
    keepSiteIcon(icon);
}

// Keeps the site's icon, once, and puts it on the web app's menu entry, so
// that the start menu and the taskbar show the site's own icon from then on.
// Only once: a chat site changes its icon to show unread messages, and that
// is not the picture to keep. To take a new one, delete icon.png.
void Window::keepSiteIcon(const QIcon &icon)
{
    const QString file = m_options.dataFolder() + u"/icon.png"_s;
    if (QFileInfo::exists(file)) {
        return;
    }
    QSize largest;
    const QList<QSize> sizes = icon.availableSizes();
    for (const QSize &size : sizes) {
        if (size.width() > largest.width()) {
            largest = size;
        }
    }
    // A 16-pixel icon blown up to taskbar size is worse than the plain one.
    if (largest.width() < 32 || !icon.pixmap(largest).save(file, "PNG")) {
        return;
    }

    // Only a menu entry that asks for it (nozaos-add-web-app writes the
    // line below) and only its Icon line.
    const QString entry =
        QStandardPaths::writableLocation(QStandardPaths::ApplicationsLocation) + u'/' + m_options.launcher() + u".desktop"_s;
    QFile in(entry);
    if (!in.open(QIODevice::ReadOnly)) {
        return;
    }
    QStringList lines = QString::fromUtf8(in.readAll()).split(u'\n');
    in.close();
    const qsizetype marker = lines.indexOf(u"X-NozaOS-WebApp-Icon=auto"_s);
    if (marker < 0) {
        return;
    }
    lines[marker] = u"X-NozaOS-WebApp-Icon=site"_s;
    for (QString &line : lines) {
        if (line.startsWith(u"Icon=")) {
            line = u"Icon="_s + file;
        }
    }
    QSaveFile out(entry);
    if (out.open(QIODevice::WriteOnly)) {
        out.write(lines.join(u'\n').toUtf8());
        out.commit();
    }
}

void Window::zoomBy(int steps)
{
    // The step nearest to the size now, then one up or down.
    int nearest = 0;
    for (int i = 1; i < ZOOM_COUNT; ++i) {
        if (qAbs(ZOOMS[i] - m_zoom) < qAbs(ZOOMS[nearest] - m_zoom)) {
            nearest = i;
        }
    }
    setZoom(ZOOMS[qBound(0, nearest + steps, ZOOM_COUNT - 1)]);
}

void Window::setZoom(qreal zoom)
{
    m_zoom = zoom;
    m_view->setZoomFactor(m_zoom);
    save();
}

void Window::toggleFullScreen()
{
    if (m_pageFullScreen) {
        // A video fills the screen: leaving is the page's to do.
        m_page->triggerAction(QWebEnginePage::ExitFullScreen);
        return;
    }
    setWindowState(windowState() ^ Qt::WindowFullScreen);
}

void Window::onFullScreen(QWebEngineFullScreenRequest request)
{
    request.accept();
    if (request.toggleOn()) {
        if (!m_pageFullScreen) {
            m_fullScreenBeforePage = isFullScreen();
        }
        m_pageFullScreen = true;
        setWindowState(windowState() | Qt::WindowFullScreen);
    } else {
        m_pageFullScreen = false;
        if (!m_fullScreenBeforePage) {
            setWindowState(windowState() & ~Qt::WindowFullScreen);
        }
    }
}

void Window::onPermission(QWebEnginePermission permission)
{
    using Type = QWebEnginePermission::PermissionType;
    if (!permission.isValid()) {
        return;
    }
    const Type type = permission.permissionType();
    const QString site = permission.origin().host();
    QString question;
    switch (type) {
    case Type::Notifications:
        question = i18n("Allow %1 to show notifications?", site);
        break;
    case Type::MediaAudioCapture:
        question = i18n("Allow %1 to use your microphone?", site);
        break;
    case Type::MediaVideoCapture:
        question = i18n("Allow %1 to use your camera?", site);
        break;
    case Type::MediaAudioVideoCapture:
        question = i18n("Allow %1 to use your camera and microphone?", site);
        break;
    case Type::DesktopVideoCapture:
        question = i18n("Allow %1 to see your screen?", site);
        break;
    case Type::DesktopAudioVideoCapture:
        question = i18n("Allow %1 to see your screen and hear the sound of this PC?", site);
        break;
    case Type::ClipboardReadWrite:
        question = i18n("Allow %1 to read what you have copied?", site);
        break;
    case Type::MouseLock:
        question = i18n("Allow %1 to hide the mouse pointer and keep it in this window?", site);
        break;
    case Type::Geolocation:
        // Refused unless the web app was started with --allow-location.
        if (!m_options.allowLocation) {
            permission.deny();
            return;
        }
        question = i18n("Allow %1 to know where you are?", site);
        break;
    default:
        // Nothing a web app here needs (the list of installed fonts).
        permission.deny();
        return;
    }

    // One question for the same thing asked twice; both get the answer.
    const QString key = u"%1 %2"_s.arg(site).arg(int(type));
    const bool onScreen = m_asking.contains(key);
    m_asking[key].append(permission);
    if (onScreen) {
        return;
    }

    auto *box = new QMessageBox(QMessageBox::Question, site, question, QMessageBox::NoButton, this);
    box->setAttribute(Qt::WA_DeleteOnClose);
    box->setTextFormat(Qt::PlainText);
    QPushButton *allow = box->addButton(i18n("Allow"), QMessageBox::AcceptRole);
    box->addButton(i18n("Don't allow"), QMessageBox::RejectRole);
    if (QWebEnginePermission::isPersistent(type)) {
        box->setInformativeText(
            i18n("Your answer is kept for this web app. To be asked again, right-click the page and choose \"Ask about permissions again\"."));
    }
    connect(box, &QMessageBox::finished, this, [this, box, allow, key, type]() {
        const bool yes = box->clickedButton() == allow;
        const QList<QWebEnginePermission> waiting = m_asking.take(key);
        if (yes && (type == Type::DesktopVideoCapture || type == Type::DesktopAudioVideoCapture)) {
            m_screenShareAllowed.start();
        }
        for (const QWebEnginePermission &one : waiting) {
            if (yes) {
                one.grant();
            } else {
                one.deny();
            }
        }
    });
    box->open();
}

// Which screen or window a call may show. Where the desktop has a chooser of
// its own (Wayland), the list here has one entry and the desktop asks next.
void Window::onScreenShare(const QWebEngineDesktopMediaRequest &request)
{
    struct Choice {
        bool screen;
        int row;
    };
    QList<Choice> choices;
    QStringList labels;
    QAbstractListModel *screens = request.screensModel();
    QAbstractListModel *windows = request.windowsModel();
    for (int row = 0; screens && row < screens->rowCount(); ++row) {
        choices.append({true, row});
        labels.append(i18n("Screen: %1", screens->data(screens->index(row)).toString()));
    }
    for (int row = 0; windows && row < windows->rowCount(); ++row) {
        choices.append({false, row});
        labels.append(i18n("Window: %1", windows->data(windows->index(row)).toString()));
    }
    if (choices.isEmpty()) {
        request.cancel();
        return;
    }

    // No second question when the person has just said yes and there is
    // nothing to choose between.
    const bool justAllowed = m_screenShareAllowed.isValid() && m_screenShareAllowed.elapsed() < 60000;
    m_screenShareAllowed.invalidate();
    qsizetype chosen = 0;
    if (choices.size() > 1 || !justAllowed) {
        bool ok = false;
        const QString label = QInputDialog::getItem(this, i18n("Share your screen"), i18n("What do you want to show?"), labels, 0, false, &ok);
        chosen = labels.indexOf(label);
        if (!ok || chosen < 0) {
            request.cancel();
            return;
        }
    }
    const Choice choice = choices.at(chosen);
    if (choice.screen) {
        request.selectScreen(screens->index(choice.row));
    } else {
        request.selectWindow(windows->index(choice.row));
    }
}

void Window::resetPermissions()
{
    const QList<QWebEnginePermission> kept = m_page->profile()->listAllPermissions();
    for (const QWebEnginePermission &one : kept) {
        one.reset();
    }
    // So that the site asks again now, not at some later moment.
    m_page->triggerAction(QWebEnginePage::Reload);
}

void Window::onDownload(QWebEngineDownloadRequest *download)
{
    QString folder = QStandardPaths::writableLocation(QStandardPaths::DownloadLocation);
    if (folder.isEmpty()) {
        folder = QDir::homePath();
    }
    QDir().mkpath(folder);
    download->setDownloadDirectory(folder);
    download->setDownloadFileName(freeName(folder, download->downloadFileName()));

    connect(download, &QWebEngineDownloadRequest::isFinishedChanged, this, [this, download]() {
        if (!download->isFinished()) {
            return;
        }
        const QString name = download->downloadFileName();
        const QString file = QDir(download->downloadDirectory()).filePath(name);
        if (download->state() == QWebEngineDownloadRequest::DownloadCompleted) {
            m_notifier->showNotice(i18n("Saved to Downloads"), name, [file]() {
                showInFolder(file);
            });
        } else if (download->state() == QWebEngineDownloadRequest::DownloadInterrupted) {
            m_notifier->showNotice(i18n("The download did not finish"), name);
        }
        download->deleteLater();
    });
    download->accept();
}

void Window::comeToFront(const QString &activationToken)
{
    // Qt hands this to the desktop with the request below.
    if (!activationToken.isEmpty()) {
        qputenv("XDG_ACTIVATION_TOKEN", activationToken.toUtf8());
    }
    setWindowState(windowState() & ~Qt::WindowMinimized);
    show();
    raise();
    activateWindow();
}

void Window::save()
{
    QSettings saved(m_options.dataFolder() + u"/window.ini"_s, QSettings::IniFormat);
    saved.setValue(u"geometry"_s, saveGeometry());
    saved.setValue(u"zoom"_s, m_zoom);
}

void Window::closeEvent(QCloseEvent *event)
{
    save();
    QMainWindow::closeEvent(event);
}

#include "moc_window.cpp"
