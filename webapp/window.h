// The window of a web app: one page, no tabs, no address bar.
#pragma once

#include <QElapsedTimer>
#include <QHash>
#include <QList>
#include <QMainWindow>
#include <QStringList>
#include <QUrl>
#include <QWebEnginePage>
#include <QWebEnginePermission>
#include <QWebEngineView>

class Notifier;
class QWebEngineDesktopMediaRequest;
class QWebEngineDownloadRequest;
class QWebEngineFullScreenRequest;
class QWebEngineNewWindowRequest;
class QWebEngineProfile;

// What the command line asked for.
struct Options {
    QString id;
    QString name;
    QUrl url;
    QString icon;
    QString userAgent;
    bool allowHttp = false;
    bool allowLocation = false;
    // Sites, besides the web app's own, whose links stay in the window.
    QStringList inside;

    // The name of the menu entry, without ".desktop"; also what the desktop
    // knows the window by.
    QString launcher() const;
    // Where this web app keeps what it saves, and what it may lose.
    QString dataFolder() const;
    QString cacheFolder() const;
};

class Page : public QWebEnginePage
{
    Q_OBJECT

public:
    Page(QWebEngineProfile *profile, const Options &options, QObject *parent);

    // On the web app's own site?
    bool isHome(const QUrl &url) const;
    // Does a link to this address open in the window (true) or in the
    // browser (false)?
    bool staysInside(const QUrl &url) const;
    // Hands an address to the default browser (or mail program).
    static void openOutside(const QUrl &url);

protected:
    bool acceptNavigationRequest(const QUrl &url, NavigationType type, bool isMainFrame) override;
    void javaScriptAlert(const QUrl &origin, const QString &message) override;
    bool javaScriptConfirm(const QUrl &origin, const QString &message) override;
    bool javaScriptPrompt(const QUrl &origin, const QString &message, const QString &defaultValue, QString *result) override;

private:
    void onNewWindow(QWebEngineNewWindowRequest &request);

    QStringList m_sites;
};

class View : public QWebEngineView
{
    Q_OBJECT

public:
    using QWebEngineView::QWebEngineView;

Q_SIGNALS:
    void startPageWanted();
    void permissionsResetWanted();

protected:
    void contextMenuEvent(QContextMenuEvent *event) override;
};

class Window : public QMainWindow
{
    Q_OBJECT

public:
    Window(const Options &options, QWebEngineProfile *profile, Notifier *notifier);

    // Brings the window to the front. The token is the desktop's proof that
    // the person asked for it (a click on the launcher or on a notification).
    void comeToFront(const QString &activationToken);
    void onDownload(QWebEngineDownloadRequest *download);

protected:
    void closeEvent(QCloseEvent *event) override;

private:
    void addKeys();
    void updateTitle();
    void onIcon(const QIcon &icon);
    void keepSiteIcon(const QIcon &icon);
    void zoomBy(int steps);
    void setZoom(qreal zoom);
    void toggleFullScreen();
    void onFullScreen(QWebEngineFullScreenRequest request);
    void onPermission(QWebEnginePermission permission);
    void onScreenShare(const QWebEngineDesktopMediaRequest &request);
    void resetPermissions();
    void save();

    Options m_options;
    Notifier *m_notifier;
    View *m_view;
    Page *m_page;
    qreal m_zoom = 1.0;
    bool m_ownIcon = false;
    bool m_fullScreenBeforePage = false;
    bool m_pageFullScreen = false;
    // Questions on screen now, with every request each one answers, so that
    // a site asking twice is asked about once.
    QHash<QString, QList<QWebEnginePermission>> m_asking;
    QElapsedTimer m_screenShareAllowed;
};
