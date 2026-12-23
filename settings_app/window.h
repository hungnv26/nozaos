// The Settings window: groups down the left, and on the right either the
// cards of a group (or of a search) or the settings page that was opened.
#pragma once

#include "catalogue.h"

#include <QWidget>

class CardList;
class PageView;
class QLabel;
class QListWidget;
class QStackedWidget;
class SearchBox;

class Window : public QWidget
{
    Q_OBJECT

public:
    explicit Window(const Catalogue &catalogue);

    // Opens a page by its id, with the words the command line gave for it.
    // False when there is no such page on this PC, or when the page that is
    // open has changes the person wants to stay with.
    bool openPage(const QString &id, const QStringList &arguments = {});

    // Started a second time: this window comes forward instead.
    void comeToFront();

protected:
    bool eventFilter(QObject *watched, QEvent *event) override;
    void closeEvent(QCloseEvent *event) override;
    void paintEvent(QPaintEvent *event) override;
    void changeEvent(QEvent *event) override;

private:
    void showGroup(int index);
    void showSearch(const QString &text);
    void showCards();
    bool leavePage();
    void open(const Card &card, const QString &group, const QStringList &arguments);
    void goBack();

    const Catalogue &m_catalogue;
    SearchBox *m_search;
    QListWidget *m_sidebar;
    QStackedWidget *m_stack;
    QLabel *m_title;
    CardList *m_cards;
    PageView *m_page;
    // The group whose cards are shown; kept while a search hides it.
    int m_group = 0;
    // The card that was opened last, to put the keyboard back on it.
    QString m_lastPage;
};
