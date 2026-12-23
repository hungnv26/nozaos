// The right-hand side of Settings while no page is open: a list of cards,
// one for each settings page of a group (or of a search).
#pragma once

#include "catalogue.h"

#include <QAbstractButton>
#include <QScrollArea>

class QLabel;
class QVBoxLayout;

// Colours worked out from the desktop's own, so that the window follows the
// light and the dark look without a list of colours of its own.
namespace Look
{
// Part of the way from one colour to another: 0 is "from", 1 is "to".
QColor between(const QColor &from, const QColor &to, qreal part);
// The surface a card is drawn on: a step lighter than the window.
QColor card(const QPalette &palette);
// The thin line around cards and between the two halves of the window.
QColor line(const QPalette &palette);
// Text that matters less: descriptions.
QColor quietText(const QPalette &palette);
}

// One card: icon, name in bold, a line of description, and ">" at the right.
// A button in every way that matters: Tab reaches it, Enter and Space press
// it, a screen reader reads its name and description.
class CardButton : public QAbstractButton
{
    Q_OBJECT

public:
    CardButton(const Card &card, QWidget *parent);

    const Card &card() const
    {
        return m_card;
    }
    QSize sizeHint() const override;
    QSize minimumSizeHint() const override;

Q_SIGNALS:
    // Arrow keys: up and down move by one card, Home and End to the first
    // and the last, left goes to the sidebar.
    void stepWanted(int by);
    void sidebarWanted();
    void gotFocus();

protected:
    void paintEvent(QPaintEvent *event) override;
    void keyPressEvent(QKeyEvent *event) override;
    void focusInEvent(QFocusEvent *event) override;
    void enterEvent(QEnterEvent *event) override;
    void leaveEvent(QEvent *event) override;

private:
    Card m_card;
};

class CardList : public QScrollArea
{
    Q_OBJECT

public:
    explicit CardList(QWidget *parent);

    // Replaces the cards. whenEmpty is what to say when there are none.
    void setCards(const QList<Card> &cards, const QString &whenEmpty = QString());
    bool isEmpty() const
    {
        return m_buttons.isEmpty();
    }
    // Puts the keyboard on the card of this page, or on the first card.
    void focusCard(const QString &page = QString());

Q_SIGNALS:
    void opened(const Card &card);
    void sidebarWanted();

private:
    QWidget *m_inside;
    QVBoxLayout *m_layout;
    QLabel *m_empty;
    QList<CardButton *> m_buttons;
};
