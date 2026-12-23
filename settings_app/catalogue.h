// What Settings has to show: the groups of the sidebar and the cards in each.
//
// The groups and cards are written down in a data file,
// /usr/share/nozaos/settings/groups.json. Each card names one settings page
// (the id KDE gives it, such as kcm_kscreen). A card whose page is not on
// this PC is left out. Every page that KDE's own Settings would list and that
// no card names goes into the one group marked "rest": true, so that nothing
// is lost by the way the cards were chosen.
//
// Nothing here needs a screen: --list and --check use it as it is.
#pragma once

#include <KPluginMetaData>

#include <QHash>
#include <QList>
#include <QString>
#include <QStringList>

// One card: a settings page, and the words and icon shown for it.
struct Card {
    QString page; // the page's id, for example kcm_kscreen
    QString name;
    QString description;
    QString icon;
    // Everything a search looks through, in small letters without tone marks.
    QString searchText;
    // The page itself, as installed.
    KPluginMetaData plugin;
};

// One line of the sidebar.
struct Group {
    QString id;
    QString name;
    QString icon;
    QList<Card> cards;
};

class Catalogue
{
public:
    // platform is how the desktop draws windows ("wayland", "xcb"); a page
    // made for another one is left out, as KDE's Settings does. Empty: such
    // pages are kept.
    explicit Catalogue(const QString &platform = QString());

    // Where the data file is on this PC; empty when it is not installed.
    static QString dataFile();

    // Reads the data file and looks at the pages installed. Without a usable
    // file every page lands in one group, so Settings still works.
    void read(const QString &file);

    // The groups that have at least one card, in the order of the data file.
    const QList<Group> &groups() const
    {
        return m_groups;
    }

    // What is wrong with the data file itself, one sentence each. English:
    // these are for whoever edits the file.
    const QStringList &faults() const
    {
        return m_faults;
    }

    // Cards left out because their page is not installed, as "group/page".
    const QStringList &notInstalled() const
    {
        return m_notInstalled;
    }

    // Cards left out because their page is installed but not meant for this
    // kind of PC or desktop, as "group/page".
    const QStringList &notForThisPc() const
    {
        return m_notForThisPc;
    }

    // The cards whose words contain every word of text, best matches first.
    QList<Card> search(const QString &text) const;

    // The card of a page and the group it is in; -1 when no card shows it.
    int groupOf(const QString &page, Card *card = nullptr) const;

    // A page by its id, wherever it is installed, also one that no card
    // shows. "kscreen" finds kcm_kscreen. Not valid when there is none.
    KPluginMetaData page(const QString &id) const;

    // Small letters, no tone marks: "Màn hình" becomes "man hinh", so that a
    // search typed without marks still finds it.
    static QString plain(const QString &text);

private:
    bool fitsThisPc(const KPluginMetaData &plugin) const;
    Card cardFor(const KPluginMetaData &plugin, const QString &name, const QString &description, const QString &icon) const;

    QString m_platform;
    QList<Group> m_groups;
    QStringList m_faults;
    QStringList m_notInstalled;
    QStringList m_notForThisPc;
    // Every page installed, by id.
    QHash<QString, KPluginMetaData> m_installed;
};
