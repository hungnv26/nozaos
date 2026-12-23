#include "site.h"

#include <QHostAddress>
#include <QUrl>

#include <libpsl.h>

using namespace Qt::StringLiterals;

QString siteOfHost(const QString &name)
{
    QString host = name.trimmed().toLower();
    while (host.endsWith(u'.')) {
        host.chop(1);
    }
    if (host.isEmpty()) {
        return host;
    }
    // An IP address has no parts to drop.
    QString bare = host;
    if (bare.startsWith(u'[') && bare.endsWith(u']')) {
        bare = bare.mid(1, bare.size() - 2);
    }
    QHostAddress address;
    if (address.setAddress(bare)) {
        return host;
    }

    // The list wants plain ASCII ("xn--…") names.
    const QByteArray ascii = QUrl::toAce(host);
    if (ascii.isEmpty()) {
        return host;
    }
    // The system's list when there is one, else the one built into the
    // library. Kept for as long as the program runs.
    static const psl_ctx_t *list = psl_latest(nullptr);
    if (list) {
        const char *site = psl_registrable_domain(list, ascii.constData());
        return QString::fromLatin1(site ? site : ascii.constData());
    }
    // No list at all: the last two parts of the name.
    const QString plain = QString::fromLatin1(ascii);
    return plain.section(u'.', -2);
}

QString siteOf(const QUrl &url)
{
    return siteOfHost(url.host());
}
