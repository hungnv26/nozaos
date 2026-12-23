// Desktop notifications, sent to the desktop's own notification service
// (org.freedesktop.Notifications) so that they look and behave like any
// other app's and are listed under the web app's name.
#pragma once

#include <QHash>
#include <QImage>
#include <QObject>
#include <QString>

#include <functional>
#include <memory>

class QWebEngineNotification;

class Notifier : public QObject
{
    Q_OBJECT

public:
    // launcher: the name of the web app's menu entry without ".desktop".
    Notifier(const QString &appName, const QString &launcher, const QString &iconName, QObject *parent = nullptr);
    ~Notifier() override;

    // A notification the web site asked for.
    void showFromSite(std::unique_ptr<QWebEngineNotification> notification);
    // A notice of our own ("Saved to Downloads").
    void showNotice(const QString &title, const QString &text, std::function<void()> whenClicked = {});

Q_SIGNALS:
    // The person clicked a notification of the site: the window should come
    // to the front. The token is what the desktop wants to see before it
    // lets a window do that.
    void windowWanted(const QString &activationToken);

private Q_SLOTS:
    void onActionInvoked(uint id, const QString &action);
    void onActivationToken(uint id, const QString &token);
    void onNotificationClosed(uint id, uint reason);

private:
    struct Shown {
        std::shared_ptr<QWebEngineNotification> fromSite;
        std::function<void()> whenClicked;
        QString tag;
    };
    void send(const QString &title, const QString &text, const QImage &picture, const Shown &shown);
    void closeOnDesktop(uint id);

    QString m_appName;
    QString m_launcher;
    QString m_iconName;
    QHash<uint, Shown> m_shown;
    QHash<QString, uint> m_byTag;
    QHash<uint, QString> m_tokens;
};
