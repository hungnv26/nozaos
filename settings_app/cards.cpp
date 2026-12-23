#include "cards.h"

#include <QEvent>
#include <QIcon>
#include <QKeyEvent>
#include <QLabel>
#include <QPainter>
#include <QPainterPath>
#include <QStyle>
#include <QVBoxLayout>

using namespace Qt::StringLiterals;

namespace
{
// Sizes in pixels as the desktop counts them; Qt scales them on a dense screen.
const int cardRadius = 8;
const int cardPadding = 18;
const int cardIcon = 32;
const int arrowRoom = 28;
// More cards than any list has: Home and End ask for a step this long.
const int farAway = 100000;
}

QColor Look::between(const QColor &from, const QColor &to, qreal part)
{
    return QColor::fromRgbF(from.redF() + (to.redF() - from.redF()) * part,
                            from.greenF() + (to.greenF() - from.greenF()) * part,
                            from.blueF() + (to.blueF() - from.blueF()) * part,
                            from.alphaF() + (to.alphaF() - from.alphaF()) * part);
}

QColor Look::card(const QPalette &palette)
{
    const QColor window = palette.color(QPalette::Window);
    // In a light look the desktop's "paper" colour is the lighter one. In a
    // dark look it is darker than the window, so the card is the window's
    // colour moved a little towards the text instead.
    if (window.lightness() < 128) {
        return between(window, palette.color(QPalette::WindowText), 0.07);
    }
    return palette.color(QPalette::Base);
}

QColor Look::line(const QPalette &palette)
{
    return between(palette.color(QPalette::Window), palette.color(QPalette::WindowText), 0.14);
}

QColor Look::quietText(const QPalette &palette)
{
    return between(palette.color(QPalette::WindowText), palette.color(QPalette::Window), 0.32);
}

CardButton::CardButton(const Card &card, QWidget *parent)
    : QAbstractButton(parent)
    , m_card(card)
{
    setFocusPolicy(Qt::StrongFocus);
    setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Fixed);
    setAttribute(Qt::WA_Hover);
    // Not drawn, but what a screen reader says.
    setText(card.name);
    setAccessibleName(card.name);
    setAccessibleDescription(card.description);
}

QSize CardButton::sizeHint() const
{
    QFont bold = font();
    bold.setBold(true);
    const int lines = QFontMetrics(bold).height() + 2 + fontMetrics().height();
    return QSize(420, qMax(lines, cardIcon) + 2 * cardPadding - 6);
}

QSize CardButton::minimumSizeHint() const
{
    return QSize(240, sizeHint().height());
}

void CardButton::paintEvent(QPaintEvent *)
{
    QPainter painter(this);
    painter.setRenderHint(QPainter::Antialiasing);
    const QPalette colours = palette();
    const QColor accent = colours.color(QPalette::Highlight);

    // The card itself. Under the pointer and while pressed it takes a little
    // of the desktop's accent colour; with the keyboard on it, an accent rim.
    QColor surface = Look::card(colours);
    if (isDown()) {
        surface = Look::between(surface, accent, 0.22);
    } else if (underMouse()) {
        surface = Look::between(surface, accent, 0.10);
    }
    const QRectF outline = QRectF(rect()).adjusted(1, 1, -1, -1);
    painter.setBrush(surface);
    painter.setPen(hasFocus() ? QPen(accent, 2) : QPen(Look::line(colours), 1));
    painter.drawRoundedRect(outline, cardRadius, cardRadius);

    const bool leftToRight = layoutDirection() == Qt::LeftToRight;
    const QRect inside = rect().adjusted(cardPadding, 0, -cardPadding, 0);

    // Icon.
    QIcon icon = QIcon::fromTheme(m_card.icon);
    if (icon.isNull()) {
        icon = QIcon::fromTheme(u"preferences-system"_s);
    }
    const QRect iconPlace = QStyle::alignedRect(layoutDirection(), Qt::AlignLeft | Qt::AlignVCenter, QSize(cardIcon, cardIcon), inside);
    icon.paint(&painter, iconPlace, Qt::AlignCenter, isEnabled() ? QIcon::Normal : QIcon::Disabled);

    // ">" at the far end, drawn rather than taken from the icon theme so
    // that it always has the colour of the text.
    const QRect arrowPlace = QStyle::alignedRect(layoutDirection(), Qt::AlignRight | Qt::AlignVCenter, QSize(8, 14), inside);
    QPainterPath arrow;
    if (leftToRight) {
        arrow.moveTo(arrowPlace.left() + 1, arrowPlace.top() + 1);
        arrow.lineTo(arrowPlace.right(), arrowPlace.center().y() + 0.5);
        arrow.lineTo(arrowPlace.left() + 1, arrowPlace.bottom());
    } else {
        arrow.moveTo(arrowPlace.right(), arrowPlace.top() + 1);
        arrow.lineTo(arrowPlace.left() + 1, arrowPlace.center().y() + 0.5);
        arrow.lineTo(arrowPlace.right(), arrowPlace.bottom());
    }
    painter.setBrush(Qt::NoBrush);
    painter.setPen(QPen(colours.color(QPalette::WindowText), 1.6, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin));
    painter.drawPath(arrow);

    // Name in bold, description under it, both cut short with "…" if the
    // window is narrow.
    QRect words = inside;
    if (leftToRight) {
        words.adjust(cardIcon + cardPadding, 0, -arrowRoom, 0);
    } else {
        words.adjust(arrowRoom, 0, -(cardIcon + cardPadding), 0);
    }
    QFont bold = font();
    bold.setBold(true);
    const QFontMetrics boldMetrics(bold);
    const QFontMetrics metrics(font());
    const int height = boldMetrics.height() + 2 + metrics.height();
    const int top = words.center().y() - height / 2;
    const int alignment = Qt::AlignLeading | Qt::AlignVCenter | Qt::TextSingleLine;
    painter.setFont(bold);
    painter.setPen(colours.color(QPalette::WindowText));
    painter.drawText(QRect(words.left(), top, words.width(), boldMetrics.height()),
                     alignment,
                     boldMetrics.elidedText(m_card.name, Qt::ElideRight, words.width()));
    painter.setFont(font());
    painter.setPen(Look::quietText(colours));
    painter.drawText(QRect(words.left(), top + boldMetrics.height() + 2, words.width(), metrics.height()),
                     alignment,
                     metrics.elidedText(m_card.description, Qt::ElideRight, words.width()));
}

void CardButton::keyPressEvent(QKeyEvent *event)
{
    switch (event->key()) {
    case Qt::Key_Return:
    case Qt::Key_Enter:
        click();
        return;
    case Qt::Key_Up:
        Q_EMIT stepWanted(-1);
        return;
    case Qt::Key_Down:
        Q_EMIT stepWanted(1);
        return;
    case Qt::Key_Home:
        Q_EMIT stepWanted(-farAway);
        return;
    case Qt::Key_End:
        Q_EMIT stepWanted(farAway);
        return;
    case Qt::Key_Left:
    case Qt::Key_Right:
        // Towards the sidebar, whichever side it is on in this language.
        if ((event->key() == Qt::Key_Left) == (layoutDirection() == Qt::LeftToRight)) {
            Q_EMIT sidebarWanted();
        }
        return;
    default:
        QAbstractButton::keyPressEvent(event);
    }
}

void CardButton::focusInEvent(QFocusEvent *event)
{
    QAbstractButton::focusInEvent(event);
    Q_EMIT gotFocus();
}

void CardButton::enterEvent(QEnterEvent *event)
{
    QAbstractButton::enterEvent(event);
    update();
}

void CardButton::leaveEvent(QEvent *event)
{
    QAbstractButton::leaveEvent(event);
    update();
}

CardList::CardList(QWidget *parent)
    : QScrollArea(parent)
    , m_inside(new QWidget(this))
    , m_layout(new QVBoxLayout(m_inside))
    , m_empty(new QLabel(m_inside))
{
    setWidgetResizable(true);
    setFrameShape(QFrame::NoFrame);
    setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
    // The window's colour shows through; only the cards are painted.
    viewport()->setAutoFillBackground(false);
    m_inside->setAutoFillBackground(false);
    // The cards take the keyboard, not the list around them.
    setFocusPolicy(Qt::NoFocus);

    m_layout->setContentsMargins(0, 0, 12, 12);
    m_layout->setSpacing(10);
    m_empty->setWordWrap(true);
    m_empty->hide();
    m_layout->addWidget(m_empty);
    m_layout->addStretch(1);
    setWidget(m_inside);
}

void CardList::setCards(const QList<Card> &cards, const QString &whenEmpty)
{
    qDeleteAll(m_buttons);
    m_buttons.clear();
    for (const Card &card : cards) {
        auto button = new CardButton(card, m_inside);
        // Before the stretch that keeps the cards at the top.
        m_layout->insertWidget(m_layout->count() - 1, button);
        connect(button, &CardButton::clicked, this, [this, button]() {
            Q_EMIT opened(button->card());
        });
        connect(button, &CardButton::sidebarWanted, this, &CardList::sidebarWanted);
        connect(button, &CardButton::gotFocus, this, [this, button]() {
            ensureWidgetVisible(button, 0, 12);
        });
        connect(button, &CardButton::stepWanted, this, [this, button](int by) {
            // A step past either end stops at the first or the last card.
            const qsizetype next = qBound(qsizetype(0), m_buttons.indexOf(button) + by, m_buttons.size() - 1);
            m_buttons.at(next)->setFocus(Qt::TabFocusReason);
        });
        m_buttons.append(button);
    }
    // Tab goes down the cards in the order they are shown.
    for (qsizetype i = 1; i < m_buttons.size(); ++i) {
        QWidget::setTabOrder(m_buttons.at(i - 1), m_buttons.at(i));
    }
    m_empty->setText(whenEmpty);
    m_empty->setVisible(cards.isEmpty() && !whenEmpty.isEmpty());
    ensureVisible(0, 0);
}

void CardList::focusCard(const QString &page)
{
    for (CardButton *button : std::as_const(m_buttons)) {
        if (button->card().page == page) {
            button->setFocus(Qt::TabFocusReason);
            return;
        }
    }
    if (!m_buttons.isEmpty()) {
        m_buttons.first()->setFocus(Qt::TabFocusReason);
    }
}
