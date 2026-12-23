#include "notifier.h"

#include <QCoreApplication>
#include <QDBusArgument>
#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusMetaType>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QWebEngineNotification>

using namespace Qt::StringLiterals;

namespace
{
const QString SERVICE = u"org.freedesktop.Notifications"_s;
const QString PATH = u"/org/freedesktop/Notifications"_s;

// A picture the way the notification service takes it ("image-data").
struct Picture {
    int width = 0;
    int height = 0;
    int bytesPerLine = 0;
    bool hasAlpha = true;
    int bitsPerSample = 8;
    int channels = 4;
    QByteArray data;
};

QDBusArgument &operator<<(QDBusArgument &argument, const Picture &picture)
{
    argument.beginStructure();
    argument << picture.width << picture.height << picture.bytesPerLine << picture.hasAlpha << picture.bitsPerSample << picture.channels
             << picture.data;
    argument.endStructure();
    return argument;
}

const QDBusArgument &operator>>(const QDBusArgument &argument, Picture &picture)
{
    argument.beginStructure();
    argument >> picture.width >> picture.height >> picture.bytesPerLine >> picture.hasAlpha >> picture.bitsPerSample >> picture.channels
        >> picture.data;
    argument.endStructure();
    return argument;
}

Picture pictureOf(const QImage &image)
{
    // Small is enough for a notification, and keeps the message small.
    QImage rgba = image;
    if (rgba.width() > 256 || rgba.height() > 256) {
        rgba = rgba.scaled(256, 256, Qt::KeepAspectRatio, Qt::SmoothTransformation);
    }
    rgba = rgba.convertToFormat(QImage::Format_RGBA8888);
    Picture picture;
    picture.width = rgba.width();
    picture.height = rgba.height();
    picture.bytesPerLine = int(rgba.bytesPerLine());
    picture.data = QByteArray(reinterpret_cast<const char *>(rgba.constBits()), int(rgba.sizeInBytes()));
    return picture;
}
}

Q_DECLARE_METATYPE(Picture)

Notifier::Notifier(const QString &appName, const QString &launcher, const QString &iconName, QObject *parent)
    : QObject(parent)
    , m_appName(appName)
    , m_launcher(launcher)
    , m_iconName(iconName)
{
    qDBusRegisterMetaType<Picture>();
    QDBusConnection bus = QDBusConnection::sessionBus();
    bus.connect(SERVICE, PATH, SERVICE, u"ActionInvoked"_s, this, SLOT(onActionInvoked(uint,QString)));
    bus.connect(SERVICE, PATH, SERVICE, u"ActivationToken"_s, this, SLOT(onActivationToken(uint,QString)));
    bus.connect(SERVICE, PATH, SERVICE, u"NotificationClosed"_s, this, SLOT(onNotificationClosed(uint,uint)));
}

Notifier::~Notifier()
{
    // The site's notifications are let go of with deleteLater() (see below);
    // make that happen now, while what they belong to is still there.
    m_shown.clear();
    QCoreApplication::sendPostedEvents(nullptr, QEvent::DeferredDelete);
}

void Notifier::showFromSite(std::unique_ptr<QWebEngineNotification> notification)
{
    if (!notification) {
        return;
    }
    Shown shown;
    // Let go of with deleteLater(): the last holder may be a function that the
    // notification itself is calling.
    shown.fromSite = std::shared_ptr<QWebEngineNotification>(notification.release(), [](QWebEngineNotification *done) {
        done->deleteLater();
    });
    shown.tag = shown.fromSite->tag();

    // The site takes a notification back (a message read on the phone).
    QWebEngineNotification *raw = shown.fromSite.get();
    connect(raw, &QWebEngineNotification::closed, this, [this, raw]() {
        for (auto it = m_shown.cbegin(); it != m_shown.cend(); ++it) {
            if (it->fromSite.get() == raw) {
                const uint id = it.key();
                m_shown.remove(id);
                closeOnDesktop(id);
                return;
            }
        }
    });

    // The service shows simple HTML in the text. What a site wrote must be
    // shown as written, never read as HTML.
    send(raw->title(), raw->message().toHtmlEscaped(), raw->icon(), shown);
    raw->show();
}

void Notifier::showNotice(const QString &title, const QString &text, std::function<void()> whenClicked)
{
    Shown shown;
    shown.whenClicked = std::move(whenClicked);
    send(title, text.toHtmlEscaped(), QImage(), shown);
}

void Notifier::send(const QString &title, const QString &text, const QImage &picture, const Shown &shown)
{
    // A newer notification with the same tag takes the place of the older.
    const uint replaces = shown.tag.isEmpty() ? 0 : m_byTag.value(shown.tag, 0);

    QVariantMap hints;
    hints.insert(u"desktop-entry"_s, m_launcher);
    if (!picture.isNull()) {
        hints.insert(u"image-data"_s, QVariant::fromValue(pictureOf(picture)));
    }
    // "default" is the click on the notification itself.
    const QStringList actions{u"default"_s, QString()};

    QDBusMessage call = QDBusMessage::createMethodCall(SERVICE, PATH, SERVICE, u"Notify"_s);
    call.setArguments({m_appName, QVariant::fromValue(replaces), m_iconName, title, text, actions, hints, -1});
    auto *watcher = new QDBusPendingCallWatcher(QDBusConnection::sessionBus().asyncCall(call), this);
    connect(watcher, &QDBusPendingCallWatcher::finished, this, [this, shown, replaces](QDBusPendingCallWatcher *finished) {
        finished->deleteLater();
        const QDBusPendingReply<uint> reply = *finished;
        if (reply.isError()) {
            return;
        }
        const uint id = reply.value();
        if (replaces != 0 && replaces != id) {
            m_shown.remove(replaces);
        }
        m_shown.insert(id, shown);
        if (!shown.tag.isEmpty()) {
            m_byTag.insert(shown.tag, id);
        }
    });
}

void Notifier::closeOnDesktop(uint id)
{
    QDBusMessage call = QDBusMessage::createMethodCall(SERVICE, PATH, SERVICE, u"CloseNotification"_s);
    call.setArguments({QVariant::fromValue(id)});
    QDBusConnection::sessionBus().asyncCall(call);
}

void Notifier::onActivationToken(uint id, const QString &token)
{
    // Arrives just before the click itself (onActionInvoked).
    if (m_shown.contains(id)) {
        m_tokens.insert(id, token);
    }
}

void Notifier::onActionInvoked(uint id, const QString &action)
{
    // The service tells every program about every click; only ours matter.
    const auto it = m_shown.constFind(id);
    if (it == m_shown.cend() || action != u"default") {
        return;
    }
    const Shown shown = *it;
    const QString token = m_tokens.take(id);
    if (shown.fromSite) {
        shown.fromSite->click();
        Q_EMIT windowWanted(token);
    }
    if (shown.whenClicked) {
        shown.whenClicked();
    }
}

void Notifier::onNotificationClosed(uint id, uint reason)
{
    Q_UNUSED(reason)
    const auto it = m_shown.constFind(id);
    if (it == m_shown.cend()) {
        return;
    }
    const Shown shown = *it;
    m_shown.erase(it);
    m_tokens.remove(id);
    if (!shown.tag.isEmpty() && m_byTag.value(shown.tag) == id) {
        m_byTag.remove(shown.tag);
    }
    if (shown.fromSite) {
        shown.fromSite->close();
    }
}

#include "moc_notifier.cpp"
