#include "catalogue.h"

#include <KAuthorized>
#include <KLocalizedString>
#include <KRuntimePlatform>

#include <QCollator>
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QRegularExpression>
#include <QSet>
#include <QStandardPaths>

#include <algorithm>

using namespace Qt::StringLiterals;

namespace
{
// Where pages are installed, under Qt's plug-in folders. These three are the
// ones KDE's own Settings lists.
QStringList listedFolders()
{
    return {u"plasma/kcms"_s, u"plasma/kcms/systemsettings"_s, u"plasma/kcms/systemsettings_qwidgets"_s};
}

// Pages KDE shows elsewhere (in its Info Center, or from a button on another
// page). A card may name one of them, and so may the command line.
QStringList otherFolders()
{
    return {u"plasma/kcms/kinfocenter"_s, u"plasma/kcms/desktop"_s};
}

// A name or description of the data file in the language of the desktop.
// The same strings are written out in texts.cpp, which is where the
// translation tools find them.
QString translated(const QString &english)
{
    return english.isEmpty() ? QString() : ki18n(english.toUtf8().constData()).toString();
}

// The names KDE's Settings has for its own groups. A page that asks for a
// group that does not exist is not listed there, and so is not owed a place
// here either. Empty when KDE's Settings is not installed.
QSet<QString> kdeGroups()
{
    QSet<QString> names;
    const QStringList folders =
        QStandardPaths::locateAll(QStandardPaths::GenericDataLocation, u"systemsettings/categories"_s, QStandardPaths::LocateDirectory);
    for (const QString &folder : folders) {
        const QStringList files = QDir(folder).entryList({u"*.desktop"_s}, QDir::Files);
        for (const QString &name : files) {
            QFile file(folder + u'/' + name);
            if (!file.open(QIODevice::ReadOnly)) {
                continue;
            }
            const QStringList lines = QString::fromUtf8(file.readAll()).split(u'\n');
            for (const QString &line : lines) {
                if (line.startsWith(u"X-KDE-System-Settings-Category=")) {
                    names.insert(line.section(u'=', 1).trimmed());
                }
            }
        }
    }
    return names;
}

// The search words a page brings along, in English and in the languages of
// the desktop.
QString keywordsOf(const KPluginMetaData &plugin)
{
    const QJsonObject raw = plugin.rawData();
    QString all = raw.value(u"X-KDE-Keywords").toString();
    const QStringList languages = KLocalizedString::languages();
    for (const QString &language : languages) {
        all += u',' + raw.value(QString(u"X-KDE-Keywords["_s + language + u']')).toString();
    }
    return all;
}

// Says so when an entry of the data file has a key this program does not
// know: most often a slip of the hand.
void checkKeys(const QJsonObject &object, const QStringList &known, const QString &where, QStringList &faults)
{
    for (auto it = object.begin(); it != object.end(); ++it) {
        if (!known.contains(it.key())) {
            faults.append(u"%1 has an unknown key \"%2\""_s.arg(where, it.key()));
        }
    }
}

// A value that must be a piece of text that is not empty.
QString textOf(const QJsonObject &object, const QString &key, const QString &where, QStringList &faults)
{
    const QJsonValue value = object.value(key);
    if (!value.isString() || value.toString().trimmed().isEmpty()) {
        faults.append(u"%1 has no \"%2\""_s.arg(where, key));
        return QString();
    }
    return value.toString();
}
}

Catalogue::Catalogue(const QString &platform)
    : m_platform(platform)
{
}

QString Catalogue::dataFile()
{
    return QStandardPaths::locate(QStandardPaths::GenericDataLocation, u"nozaos/settings/groups.json"_s);
}

QString Catalogue::plain(const QString &text)
{
    QString out;
    // Taken apart, "à" is an "a" followed by its mark; the marks are dropped.
    const QString apart = text.normalized(QString::NormalizationForm_D);
    for (const QChar letter : apart) {
        if (letter.isMark()) {
            continue;
        }
        // The one Vietnamese letter that does not come apart.
        out += (letter == u'đ' || letter == u'Đ') ? u'd' : letter.toLower();
    }
    return out.simplified();
}

// The same rules as KDE's Settings: not hidden, not switched off by the
// PC's administrator, and made for this kind of desktop and device.
bool Catalogue::fitsThisPc(const KPluginMetaData &plugin) const
{
    if (plugin.isHidden() || !KAuthorized::authorizeControlModule(plugin.pluginId())) {
        return false;
    }
    const QStringList platforms = plugin.value(u"X-KDE-OnlyShowOnQtPlatforms", QStringList());
    if (!m_platform.isEmpty() && !platforms.isEmpty()) {
        const bool fits = std::any_of(platforms.begin(), platforms.end(), [this](const QString &platform) {
            return m_platform.startsWith(platform);
        });
        if (!fits) {
            return false;
        }
    }
    const QStringList wanted = plugin.formFactors();
    if (wanted.isEmpty() || wanted.contains(u"all"_s)) {
        return true;
    }
    // An ordinary PC does not say what it is; phones and tablets do.
    QStringList kinds = KRuntimePlatform::runtimePlatform();
    if (kinds.isEmpty()) {
        kinds.append(u"desktop"_s);
    }
    return std::any_of(wanted.begin(), wanted.end(), [&kinds](const QString &kind) {
        return kinds.contains(kind);
    });
}

// A card for an installed page. Empty words or icon: the page's own.
Card Catalogue::cardFor(const KPluginMetaData &plugin, const QString &name, const QString &description, const QString &icon) const
{
    Card card;
    card.page = plugin.pluginId();
    card.plugin = plugin;
    card.name = name.isEmpty() ? plugin.name() : translated(name);
    card.description = description.isEmpty() ? plugin.description() : translated(description);
    card.icon = icon.isEmpty() ? plugin.iconName() : icon;
    // A search finds the card by what it says here, by what it says in
    // English, by the page's own name and by the page's search words.
    const QJsonObject own = plugin.rawData().value(u"KPlugin").toObject();
    const QStringList words{card.name,
                            card.description,
                            name,
                            description,
                            plugin.name(),
                            plugin.description(),
                            own.value(u"Name").toString(),
                            own.value(u"Description").toString(),
                            keywordsOf(plugin),
                            card.page};
    card.searchText = plain(words.join(u' '));
    return card;
}

void Catalogue::read(const QString &file)
{
    m_groups.clear();
    m_faults.clear();
    m_notInstalled.clear();
    m_notForThisPc.clear();
    m_installed.clear();

    // The pages on this PC, and among them the ones KDE's Settings lists.
    const QSet<QString> known = kdeGroups();
    QList<KPluginMetaData> listed;
    const QStringList firstFolders = listedFolders();
    for (const QString &folder : firstFolders) {
        const QList<KPluginMetaData> plugins = KPluginMetaData::findPlugins(folder);
        for (const KPluginMetaData &plugin : plugins) {
            if (m_installed.contains(plugin.pluginId())) {
                continue;
            }
            m_installed.insert(plugin.pluginId(), plugin);
            const QString inGroup = plugin.value(u"X-KDE-System-Settings-Parent-Category");
            const QString inGroup2 = plugin.value(u"X-KDE-System-Settings-Parent-Category-V2");
            const bool hasPlace = known.isEmpty() ? !(inGroup.isEmpty() && inGroup2.isEmpty()) : (known.contains(inGroup) || known.contains(inGroup2));
            if (hasPlace && fitsThisPc(plugin)) {
                listed.append(plugin);
            }
        }
    }
    const QStringList moreFolders = otherFolders();
    for (const QString &folder : moreFolders) {
        const QList<KPluginMetaData> plugins = KPluginMetaData::findPlugins(folder);
        for (const KPluginMetaData &plugin : plugins) {
            if (!m_installed.contains(plugin.pluginId())) {
                m_installed.insert(plugin.pluginId(), plugin);
            }
        }
    }

    // The data file.
    QJsonArray groups;
    QFile data(file);
    if (file.isEmpty()) {
        m_faults.append(u"the data file nozaos/settings/groups.json is not installed"_s);
    } else if (!data.open(QIODevice::ReadOnly)) {
        m_faults.append(u"%1 cannot be read"_s.arg(file));
    } else {
        QJsonParseError error;
        const QJsonDocument document = QJsonDocument::fromJson(data.readAll(), &error);
        if (error.error != QJsonParseError::NoError) {
            m_faults.append(u"%1 is not sound JSON: %2"_s.arg(file, error.errorString()));
        } else if (!document.isObject() || !document.object().value(u"groups").isArray()) {
            m_faults.append(u"%1 has no list named \"groups\""_s.arg(file));
        } else {
            checkKeys(document.object(), {u"about"_s, u"groups"_s}, u"the file"_s, m_faults);
            groups = document.object().value(u"groups").toArray();
        }
    }

    static const QRegularExpression plainId(u"^[a-z][a-z0-9-]*$"_s);
    static const QRegularExpression pageId(u"^[A-Za-z0-9_.-]+$"_s);
    QList<Group> all;
    QSet<QString> groupIds;
    QSet<QString> onACard;
    int restAt = -1;
    for (qsizetype g = 0; g < groups.size(); ++g) {
        const QJsonObject entry = groups.at(g).toObject();
        Group group;
        group.id = entry.value(u"id").toString();
        const QString where = group.id.isEmpty() ? u"group %1"_s.arg(g + 1) : u"group \"%1\""_s.arg(group.id);
        if (!groups.at(g).isObject()) {
            m_faults.append(u"%1 is not an object"_s.arg(where));
            continue;
        }
        checkKeys(entry, {u"id"_s, u"name"_s, u"icon"_s, u"cards"_s, u"rest"_s}, where, m_faults);
        if (!plainId.match(group.id).hasMatch()) {
            m_faults.append(u"%1 needs an \"id\" of small letters, digits and hyphens"_s.arg(where));
            continue;
        }
        if (groupIds.contains(group.id)) {
            m_faults.append(u"%1 is in the file twice"_s.arg(where));
            continue;
        }
        groupIds.insert(group.id);
        group.name = translated(textOf(entry, u"name"_s, where, m_faults));
        group.icon = textOf(entry, u"icon"_s, where, m_faults);
        if (entry.value(u"rest").toBool()) {
            if (restAt >= 0) {
                m_faults.append(u"%1: only one group may have \"rest\""_s.arg(where));
            } else {
                restAt = all.size();
            }
        } else if (!entry.value(u"cards").isArray() || entry.value(u"cards").toArray().isEmpty()) {
            m_faults.append(u"%1 has no \"cards\""_s.arg(where));
        }
        const QJsonArray cards = entry.value(u"cards").toArray();
        for (qsizetype c = 0; c < cards.size(); ++c) {
            const QJsonObject item = cards.at(c).toObject();
            const QString page = item.value(u"page").toString();
            const QString what = page.isEmpty() ? u"card %1 of %2"_s.arg(c + 1).arg(where) : u"card \"%1\" of %2"_s.arg(page, where);
            checkKeys(item, {u"page"_s, u"name"_s, u"description"_s, u"icon"_s}, what, m_faults);
            if (!pageId.match(page).hasMatch()) {
                m_faults.append(u"%1 needs a \"page\""_s.arg(what));
                continue;
            }
            const QString name = textOf(item, u"name"_s, what, m_faults);
            const QString description = textOf(item, u"description"_s, what, m_faults);
            if (onACard.contains(page)) {
                m_faults.append(u"%1: this page already has a card"_s.arg(what));
                continue;
            }
            onACard.insert(page);
            const auto plugin = m_installed.constFind(page);
            if (plugin == m_installed.constEnd()) {
                m_notInstalled.append(group.id + u'/' + page);
            } else if (!fitsThisPc(*plugin)) {
                m_notForThisPc.append(group.id + u'/' + page);
            } else {
                group.cards.append(cardFor(*plugin, name, description, item.value(u"icon").toString()));
            }
        }
        all.append(group);
    }

    // Whatever KDE's Settings lists and no card names. Without a group for
    // them in the file (or without a file) they still get one.
    if (restAt < 0) {
        if (!groups.isEmpty()) {
            m_faults.append(u"no group has \"rest\": true, so pages without a card would be lost"_s);
        }
        Group more;
        more.id = u"more"_s;
        more.name = i18n("More settings");
        more.icon = u"preferences-other"_s;
        restAt = all.size();
        all.append(more);
    }
    QList<Card> rest;
    for (const KPluginMetaData &plugin : std::as_const(listed)) {
        if (!onACard.contains(plugin.pluginId())) {
            rest.append(cardFor(plugin, QString(), QString(), QString()));
        }
    }
    QCollator byName;
    byName.setCaseSensitivity(Qt::CaseInsensitive);
    std::sort(rest.begin(), rest.end(), [&byName](const Card &one, const Card &other) {
        return byName.compare(one.name, other.name) < 0;
    });
    all[restAt].cards.append(rest);

    for (const Group &group : std::as_const(all)) {
        if (!group.cards.isEmpty()) {
            m_groups.append(group);
        }
    }
}

QList<Card> Catalogue::search(const QString &text) const
{
    const QStringList words = plain(text).split(u' ', Qt::SkipEmptyParts);
    if (words.isEmpty()) {
        return {};
    }
    const auto holdsAll = [&words](const QString &where) {
        return std::all_of(words.begin(), words.end(), [&where](const QString &word) {
            return where.contains(word);
        });
    };
    // A card whose name matches comes before one that only matches in its
    // description or search words.
    QList<Card> byName;
    QList<Card> otherwise;
    for (const Group &group : m_groups) {
        for (const Card &card : group.cards) {
            if (holdsAll(plain(card.name))) {
                byName.append(card);
            } else if (holdsAll(card.searchText)) {
                otherwise.append(card);
            }
        }
    }
    return byName + otherwise;
}

int Catalogue::groupOf(const QString &page, Card *card) const
{
    for (qsizetype g = 0; g < m_groups.size(); ++g) {
        for (const Card &one : m_groups.at(g).cards) {
            if (one.page == page) {
                if (card) {
                    *card = one;
                }
                return int(g);
            }
        }
    }
    return -1;
}

KPluginMetaData Catalogue::page(const QString &id) const
{
    const auto found = m_installed.constFind(id);
    if (found != m_installed.constEnd()) {
        return *found;
    }
    return m_installed.value(u"kcm_"_s + id);
}
