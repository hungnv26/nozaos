// The right-hand side of Settings while a page is open: a bar with the way
// back and the page's name, the page itself, and under it Apply, Reset and
// Defaults where the page has a use for them.
//
// The pages are KDE's settings pages (and NozaOS's own, which are made the
// same way). KCModuleLoader, from KDE's KCMUtils, loads one by its id and
// hands back something to put in a window; that is also how KDE's own
// Settings shows them.
#pragma once

#include <KPluginMetaData>

#include <QWidget>

class KCModule;
class QLabel;
class QPushButton;
class QScrollArea;
class QToolButton;
class QVBoxLayout;

class PageView : public QWidget
{
    Q_OBJECT

public:
    explicit PageView(QWidget *parent);
    ~PageView() override;

    // Shows a page. group and name are the words for the bar at the top.
    // Call leave() first if a page is open.
    void open(const KPluginMetaData &plugin, const QString &group, const QString &name, const QStringList &arguments);

    // Closes the page that is open. If it has changes that were not applied,
    // asks first; false means the person chose to stay.
    bool leave();

    // The id of the page that is open; empty when none is.
    QString page() const
    {
        return m_page;
    }

    // Hands new words to the page that is open, when Settings is started
    // again for the same page.
    void tellPage(const QStringList &arguments);

Q_SIGNALS:
    void backWanted();

private:
    void close();
    void showButtons();

    QString m_page;
    KCModule *m_module = nullptr;
    // True for a page that only shows facts: no buttons under it.
    bool m_onlyShows = false;
    // True while leave() has its question on the screen.
    bool m_asking = false;
    QVBoxLayout *m_layout;
    QScrollArea *m_scroll = nullptr;
    QToolButton *m_back;
    QLabel *m_group;
    QLabel *m_name;
    QWidget *m_buttons;
    QPushButton *m_apply;
    QPushButton *m_reset;
    QPushButton *m_defaults;
};
