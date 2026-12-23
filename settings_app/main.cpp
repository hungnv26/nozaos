// nozaos-settings: the Settings app of NozaOS. Groups down the left, cards
// on the right, and behind each card one of the settings pages that KDE and
// NozaOS provide, shown inside this window.
//
//     nozaos-settings                 the window
//     nozaos-settings kcm_kscreen     the window, with that page open
//     nozaos-settings --list          the groups and cards, as text
//     nozaos-settings --check         is the list of cards sound for this PC?
//
// It runs once for each account: started again, the window that is already
// open comes forward (and opens the page named, if one was). README.md has
// the rest.
#include "catalogue.h"
#include "window.h"

#include <KDBusService>
#include <KLocalizedString>

#include <QApplication>
#include <QCommandLineParser>
#include <QTextStream>

using namespace Qt::StringLiterals;

namespace
{
void nameTheProgram()
{
    QCoreApplication::setApplicationName(u"nozaos-settings"_s);
    QCoreApplication::setApplicationVersion(QStringLiteral(NOZAOS_SETTINGS_VERSION));
    // With the name above, this makes the program known to the desktop's
    // message bus as org.nozaos.nozaos-settings, which is how a second
    // start finds the first.
    QCoreApplication::setOrganizationDomain(u"nozaos.org"_s);
    KLocalizedString::setApplicationDomain("nozaos-settings");
}

struct Asked {
    bool list = false;
    bool check = false;
    QString page;
    QStringList pageArguments;
};

void describe(QCommandLineParser &parser)
{
    parser.setApplicationDescription(i18n("The settings of this PC."));
    parser.addOption(QCommandLineOption(u"list"_s, i18n("Print the groups and the cards in each, then leave.")));
    parser.addOption(QCommandLineOption(u"check"_s, i18n("Check the list of cards against the pages installed on this PC, then leave.")));
    parser.addOption(QCommandLineOption(u"args"_s, i18n("Words to hand to the page that is opened."), u"words"_s));
    parser.addPositionalArgument(u"page"_s, i18n("A page to open at once, for example kcm_kscreen."), u"[page]"_s);
}

Asked read(const QCommandLineParser &parser)
{
    Asked asked;
    asked.list = parser.isSet(u"list"_s);
    asked.check = parser.isSet(u"check"_s);
    asked.page = parser.positionalArguments().value(0);
    asked.pageArguments = parser.value(u"args"_s).split(u' ', Qt::SkipEmptyParts);
    return asked;
}

// Without a window to ask, the kind of desktop is read from what the
// session says about itself.
QString platformWithoutWindow()
{
    if (!qEnvironmentVariableIsEmpty("WAYLAND_DISPLAY")) {
        return u"wayland"_s;
    }
    if (!qEnvironmentVariableIsEmpty("DISPLAY")) {
        return u"xcb"_s;
    }
    return QString();
}

// --list: one line for each group, and under it one for each card. The ids
// come first, so that a script can pick them out; the names follow.
int list(const Catalogue &catalogue)
{
    QTextStream out(stdout);
    for (const Group &group : catalogue.groups()) {
        out << group.id << '\t' << group.name << '\n';
        for (const Card &card : group.cards) {
            out << "    " << card.page << '\t' << card.name << '\t' << card.description << '\n';
        }
    }
    return 0;
}

// --check: 0 when the data file is sound and every card has its page on
// this PC, 1 otherwise, with a line for each thing that is wrong.
int check(const Catalogue &catalogue)
{
    QTextStream out(stdout);
    for (const QString &fault : catalogue.faults()) {
        out << "FAULT  " << fault << '\n';
    }
    for (const QString &card : catalogue.notInstalled()) {
        out << "MISSING  " << card << '\n';
    }
    for (const QString &card : catalogue.notForThisPc()) {
        out << "LEFT OUT  " << card << '\n';
    }
    qsizetype cards = 0;
    for (const Group &group : catalogue.groups()) {
        cards += group.cards.size();
        for (const Card &card : group.cards) {
            if (card.name.trimmed().isEmpty()) {
                out << "FAULT  " << group.id << '/' << card.page << " has no name\n";
                return 1;
            }
        }
    }
    const bool sound = catalogue.faults().isEmpty() && catalogue.notInstalled().isEmpty();
    out << (sound ? "OK  " : "NOT OK  ") << catalogue.groups().size() << " groups, " << cards << " cards\n";
    return sound ? 0 : 1;
}
}

int main(int argc, char **argv)
{
    QStringList arguments;
    for (int i = 0; i < argc; ++i) {
        arguments.append(QString::fromLocal8Bit(argv[i]));
    }

    // --help, --version, --list and --check need no screen, so they are
    // dealt with before anything that does.
    Asked asked;
    {
        int count = argc;
        QCoreApplication reader(count, argv);
        nameTheProgram();
        QCommandLineParser parser;
        describe(parser);
        parser.addHelpOption();
        parser.addVersionOption();
        parser.process(arguments);
        asked = read(parser);
        if (asked.list || asked.check) {
            Catalogue catalogue(platformWithoutWindow());
            catalogue.read(Catalogue::dataFile());
            return asked.check ? check(catalogue) : list(catalogue);
        }
    }

    QApplication app(argc, argv);
    nameTheProgram();
    QGuiApplication::setApplicationDisplayName(i18n("Settings"));
    // What the desktop knows the window by: the taskbar files it under the
    // menu entry of the same name.
    QGuiApplication::setDesktopFileName(u"nozaos-settings"_s);

    // One Settings for each account. If one is running, this line passes
    // the command line to it and ends this start.
    KDBusService once(KDBusService::Unique);

    Catalogue catalogue(QGuiApplication::platformName());
    catalogue.read(Catalogue::dataFile());
    for (const QString &fault : catalogue.faults()) {
        qWarning("nozaos-settings: %s", qUtf8Printable(fault));
    }

    Window window(catalogue);
    QObject::connect(&once, &KDBusService::activateRequested, &window, [&window](const QStringList &again) {
        // What the second start was asked for. Read without leaving on a
        // mistake: this is the first start, and it stays.
        QCommandLineParser parser;
        describe(parser);
        if (!again.isEmpty() && parser.parse(again)) {
            const Asked second = read(parser);
            if (!second.page.isEmpty()) {
                window.openPage(second.page, second.pageArguments);
            }
        }
        window.comeToFront();
    });
    if (!asked.page.isEmpty()) {
        window.openPage(asked.page, asked.pageArguments);
    }
    window.show();
    return app.exec();
}
