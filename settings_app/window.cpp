#include "window.h"

#include "cards.h"
#include "pageview.h"

#include <KLocalizedString>
#include <KWindowSystem>

#include <QApplication>
#include <QCloseEvent>
#include <QGuiApplication>
#include <QHBoxLayout>
#include <QInputMethod>
#include <QInputMethodEvent>
#include <QKeyEvent>
#include <QLabel>
#include <QLineEdit>
#include <QListWidget>
#include <QPainter>
#include <QShortcut>
#include <QSignalBlocker>
#include <QStackedWidget>
#include <QStyledItemDelegate>
#include <QVBoxLayout>

#include <functional>

using namespace Qt::StringLiterals;

namespace
{
const int sidebarWidth = 272;
const int rowHeight = 42;
const int rowIcon = 24;

// Draws one line of the sidebar: icon and name, and behind the chosen one a
// rounded patch in the desktop's accent colour, as in the mockup.
class SidebarLine : public QStyledItemDelegate
{
public:
    using QStyledItemDelegate::QStyledItemDelegate;

    QSize sizeHint(const QStyleOptionViewItem &, const QModelIndex &) const override
    {
        return QSize(sidebarWidth - 24, rowHeight);
    }

    void paint(QPainter *painter, const QStyleOptionViewItem &option, const QModelIndex &index) const override
    {
        painter->save();
        painter->setRenderHint(QPainter::Antialiasing);
        const QColor accent = option.palette.color(QPalette::Highlight);
        const bool chosen = option.state & QStyle::State_Selected;
        const QRectF patch = QRectF(option.rect).adjusted(1, 2, -1, -2);
        if (chosen) {
            QColor fill = accent;
            fill.setAlphaF(0.24f);
            painter->setBrush(fill);
            // With the keyboard in the sidebar the patch gets a rim, so that
            // it is plain where the arrow keys act.
            painter->setPen((option.state & QStyle::State_HasFocus) ? QPen(accent, 1.5) : QPen(Qt::NoPen));
            painter->drawRoundedRect(patch, 7, 7);
        } else if (option.state & QStyle::State_MouseOver) {
            QColor fill = option.palette.color(QPalette::WindowText);
            fill.setAlphaF(0.06f);
            painter->setBrush(fill);
            painter->setPen(Qt::NoPen);
            painter->drawRoundedRect(patch, 7, 7);
        }

        const QRect inside = option.rect.adjusted(14, 0, -10, 0);
        const QRect iconPlace = QStyle::alignedRect(option.direction, Qt::AlignLeft | Qt::AlignVCenter, QSize(rowIcon, rowIcon), inside);
        index.data(Qt::DecorationRole).value<QIcon>().paint(painter, iconPlace);

        QRect words = inside;
        if (option.direction == Qt::LeftToRight) {
            words.setLeft(iconPlace.right() + 14);
        } else {
            words.setRight(iconPlace.left() - 14);
        }
        QFont font = option.font;
        font.setBold(chosen);
        painter->setFont(font);
        painter->setPen(option.palette.color(QPalette::WindowText));
        const QString name = QFontMetrics(font).elidedText(index.data(Qt::DisplayRole).toString(), Qt::ElideRight, words.width());
        painter->drawText(words, Qt::AlignLeading | Qt::AlignVCenter | Qt::TextSingleLine, name);
        painter->restore();
    }
};

// The sidebar's list. Right and Enter go over to the cards.
class Sidebar : public QListWidget
{
public:
    using QListWidget::QListWidget;
    std::function<void()> cardsWanted;

protected:
    void keyPressEvent(QKeyEvent *event) override
    {
        const int towardsCards = layoutDirection() == Qt::LeftToRight ? Qt::Key_Right : Qt::Key_Left;
        if (event->key() == towardsCards || event->key() == Qt::Key_Return || event->key() == Qt::Key_Enter) {
            if (cardsWanted) {
                cardsWanted();
            }
            return;
        }
        QListWidget::keyPressEvent(event);
    }
};

}

// The search box. Down goes to the first card found.
//
// Vietnamese (and Chinese, Japanese…) is typed through an input method: the
// letters of the word being typed are shown in the box, but are not part of
// its text until the word is finished. A search that waited for that would
// stand still while the person types, so the unfinished word counts too.
class SearchBox : public QLineEdit
{
public:
    using QLineEdit::QLineEdit;
    std::function<void()> cardsWanted;
    std::function<void()> typedChanged;

    // What the box shows: its text and the word still being typed.
    QString typed() const
    {
        QString all = text();
        all.insert(qMin(qsizetype(cursorPosition()), all.size()), m_unfinished);
        return all;
    }

    // Empties the box, the unfinished word included. tell: whether to say
    // so through typedChanged; false when the caller deals with it itself.
    void forget(bool tell = true)
    {
        const bool hadSomething = !typed().isEmpty();
        m_quiet = true;
        if (!m_unfinished.isEmpty()) {
            m_unfinished.clear();
            if (hasFocus()) {
                QGuiApplication::inputMethod()->reset();
            }
        }
        clear();
        m_quiet = false;
        if (tell && hadSomething && typedChanged) {
            typedChanged();
        }
    }

    // True while forget() is at work: a change of text then is no typing.
    bool quiet() const
    {
        return m_quiet;
    }

protected:
    void keyPressEvent(QKeyEvent *event) override
    {
        if (event->key() == Qt::Key_Down || event->key() == Qt::Key_Return || event->key() == Qt::Key_Enter) {
            if (cardsWanted) {
                cardsWanted();
            }
            return;
        }
        QLineEdit::keyPressEvent(event);
    }

    void inputMethodEvent(QInputMethodEvent *event) override
    {
        const QString before = typed();
        // Set first: taking the finished word into the text reports a
        // change, and typed() must be right by then.
        m_unfinished = event->preeditString();
        QLineEdit::inputMethodEvent(event);
        if (typed() != before && typedChanged && !m_quiet) {
            typedChanged();
        }
    }

private:
    QString m_unfinished;
    // Set while forget() empties the box, which must not look like typing.
    // (Qt is still told of the change: its own button for emptying the box
    // hides itself on hearing it.)
    bool m_quiet = false;
};

Window::Window(const Catalogue &catalogue)
    : m_catalogue(catalogue)
{
    setWindowIcon(QIcon::fromTheme(u"preferences-system"_s));
    setMinimumSize(760, 480);
    resize(1040, 700);

    auto halves = new QHBoxLayout(this);
    halves->setContentsMargins(0, 0, 0, 0);
    halves->setSpacing(0);

    // Left: the search box and the groups.
    auto left = new QVBoxLayout;
    left->setContentsMargins(12, 14, 12, 12);
    left->setSpacing(10);
    m_search = new SearchBox(this);
    m_search->setPlaceholderText(i18n("Search settings"));
    m_search->setAccessibleName(i18n("Search settings"));
    m_search->setClearButtonEnabled(true);
    m_search->addAction(QIcon::fromTheme(u"search"_s), QLineEdit::LeadingPosition);
    m_search->setMinimumHeight(34);
    auto sidebar = new Sidebar(this);
    m_sidebar = sidebar;
    m_sidebar->setItemDelegate(new SidebarLine(m_sidebar));
    m_sidebar->setFrameShape(QFrame::NoFrame);
    m_sidebar->viewport()->setAutoFillBackground(false);
    m_sidebar->setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
    m_sidebar->setMouseTracking(true);
    m_sidebar->viewport()->setAttribute(Qt::WA_Hover);
    m_sidebar->setAccessibleName(i18n("Groups of settings"));
    for (const Group &group : m_catalogue.groups()) {
        QIcon icon = QIcon::fromTheme(group.icon);
        if (icon.isNull()) {
            icon = QIcon::fromTheme(u"preferences-system"_s);
        }
        m_sidebar->addItem(new QListWidgetItem(icon, group.name));
    }
    left->addWidget(m_search);
    left->addWidget(m_sidebar, 1);
    auto leftSide = new QWidget(this);
    leftSide->setLayout(left);
    leftSide->setFixedWidth(sidebarWidth);
    halves->addWidget(leftSide);
    // Room for the line between the halves, drawn in paintEvent().
    halves->addSpacing(1);

    // Right: the cards, or the page that is open.
    m_stack = new QStackedWidget(this);
    auto cardsSide = new QWidget(m_stack);
    auto right = new QVBoxLayout(cardsSide);
    right->setContentsMargins(28, 18, 16, 0);
    right->setSpacing(16);
    m_title = new QLabel(cardsSide);
    QFont big = font();
    big.setPointSizeF(big.pointSizeF() * 2.1);
    big.setWeight(QFont::DemiBold);
    m_title->setFont(big);
    m_cards = new CardList(cardsSide);
    right->addWidget(m_title);
    right->addWidget(m_cards, 1);
    m_stack->addWidget(cardsSide);
    m_page = new PageView(m_stack);
    m_stack->addWidget(m_page);
    halves->addWidget(m_stack, 1);

    setTabOrder(m_search, m_sidebar);
    setTabOrder(m_sidebar, m_cards);

    connect(m_sidebar, &QListWidget::currentRowChanged, this, [this](int row) {
        // -1 is a search taking the mark off the sidebar.
        if (row < 0) {
            return;
        }
        if (!leavePage()) {
            // The person stays with the page: the mark goes back too.
            const QSignalBlocker quiet(m_sidebar);
            m_sidebar->setCurrentRow(m_search->typed().trimmed().isEmpty() ? m_group : -1);
            return;
        }
        m_group = row;
        // Choosing a group ends a search.
        if (!m_search->typed().isEmpty()) {
            m_search->forget(false);
        }
        showGroup(row);
    });
    // A click on the group that is already chosen, while a page is open,
    // leads back to its cards.
    connect(m_sidebar, &QListWidget::itemClicked, this, [this](QListWidgetItem *item) {
        if (m_stack->currentWidget() == m_page && m_sidebar->row(item) == m_group) {
            goBack();
        }
    });
    sidebar->cardsWanted = [this]() {
        if (leavePage()) {
            showCards();
            m_cards->focusCard();
        }
    };
    m_search->cardsWanted = [this]() {
        if (m_stack->currentWidget() != m_page) {
            m_cards->focusCard();
        }
    };
    m_search->typedChanged = [this]() {
        const QString text = m_search->typed();
        if (!leavePage()) {
            // The person stays with the page: the search is taken back.
            m_search->forget(false);
            return;
        }
        if (text.trimmed().isEmpty()) {
            const QSignalBlocker quiet(m_sidebar);
            m_sidebar->setCurrentRow(m_group);
            showGroup(m_group);
        } else {
            showSearch(text);
        }
    };
    connect(m_search, &QLineEdit::textChanged, this, [this]() {
        if (!m_search->quiet()) {
            m_search->typedChanged();
        }
    });
    connect(m_cards, &CardList::opened, this, [this](const Card &card) {
        const int group = m_catalogue.groupOf(card.page);
        open(card, group >= 0 ? m_catalogue.groups().at(group).name : QString(), {});
    });
    connect(m_cards, &CardList::sidebarWanted, this, [this]() {
        (m_sidebar->currentRow() >= 0 ? static_cast<QWidget *>(m_sidebar) : static_cast<QWidget *>(m_search))->setFocus(Qt::TabFocusReason);
    });
    connect(m_page, &PageView::backWanted, this, &Window::goBack);

    // Keys that work wherever the keyboard is. Esc and Alt+Left lead back
    // from a page; Esc also ends a search. Ctrl+F goes to the search box.
    // A page that has a use of its own for Esc (to close a menu, say) gets
    // it first.
    auto escape = new QShortcut(QKeySequence(Qt::Key_Escape), this);
    connect(escape, &QShortcut::activated, this, [this]() {
        if (m_stack->currentWidget() == m_page) {
            goBack();
        } else if (!m_search->typed().isEmpty()) {
            m_search->forget();
            m_sidebar->setFocus(Qt::OtherFocusReason);
        }
    });
    // Alt+Left is dealt with in eventFilter().
    qApp->installEventFilter(this);
    auto find = new QShortcut(QKeySequence(QKeySequence::Find), this);
    connect(find, &QShortcut::activated, this, [this]() {
        m_search->setFocus(Qt::ShortcutFocusReason);
        m_search->selectAll();
    });
    auto quit = new QShortcut(QKeySequence(QKeySequence::Quit), this);
    connect(quit, &QShortcut::activated, this, &QWidget::close);

    if (m_sidebar->count() > 0) {
        m_sidebar->setCurrentRow(0);
    } else {
        m_title->setText(i18n("Settings"));
        m_cards->setCards({}, i18n("No settings pages are installed on this PC."));
    }
    m_sidebar->setFocus(Qt::OtherFocusReason);
}

// True when no page is open, or the open one could be closed. False when it
// has changes and the person chose to stay.
bool Window::leavePage()
{
    return m_stack->currentWidget() != m_page || m_page->leave();
}

void Window::showGroup(int index)
{
    if (index < 0 || index >= m_catalogue.groups().size()) {
        return;
    }
    const Group &group = m_catalogue.groups().at(index);
    m_title->setText(group.name);
    m_cards->setCards(group.cards);
    showCards();
}

void Window::showSearch(const QString &text)
{
    {
        // No group is marked while the cards come from all of them.
        const QSignalBlocker quiet(m_sidebar);
        m_sidebar->setCurrentRow(-1);
    }
    m_title->setText(i18n("Search results"));
    m_cards->setCards(m_catalogue.search(text), i18n("Nothing found for “%1”.", text.trimmed()));
    showCards();
}

void Window::showCards()
{
    m_stack->setCurrentIndex(0);
    setWindowTitle(QString());
}

void Window::open(const Card &card, const QString &group, const QStringList &arguments)
{
    m_lastPage = card.page;
    m_page->open(card.plugin, group, card.name, arguments);
    m_stack->setCurrentWidget(m_page);
    // Qt adds " — Settings".
    setWindowTitle(card.name);
    // One line for whoever reads the log, and for the boot test.
    qInfo("Opened %s", qUtf8Printable(card.page));
}

bool Window::openPage(const QString &id, const QStringList &arguments)
{
    const KPluginMetaData plugin = m_catalogue.page(id);
    if (!plugin.isValid()) {
        qWarning("%s", qUtf8Printable(i18n("There is no settings page named “%1” on this PC.", id)));
        return false;
    }
    if (m_page->page() == plugin.pluginId()) {
        m_page->tellPage(arguments);
        return true;
    }
    if (!m_page->leave()) {
        return false;
    }
    Card card;
    const int group = m_catalogue.groupOf(plugin.pluginId(), &card);
    if (group >= 0) {
        // Back then leads to the cards the page is among.
        m_search->forget();
        m_sidebar->setCurrentRow(group);
        open(card, m_catalogue.groups().at(group).name, arguments);
    } else {
        // A page no card shows: one of KDE's information pages, for example.
        card.page = plugin.pluginId();
        card.name = plugin.name();
        card.plugin = plugin;
        open(card, QString(), arguments);
    }
    return true;
}

void Window::goBack()
{
    if (m_stack->currentWidget() != m_page || !m_page->leave()) {
        return;
    }
    showCards();
    m_cards->focusCard(m_lastPage);
}

void Window::comeToFront()
{
    setWindowState(windowState() & ~Qt::WindowMinimized);
    show();
    // The desktop only lets a window come forward with proof that the
    // person asked for it. The second start received that proof and passed
    // it on; these two hand it to the desktop.
    KWindowSystem::updateStartupId(windowHandle());
    KWindowSystem::activateWindow(windowHandle());
}

// Alt+Left leads back from a page. It is caught here, on its way to
// whatever has the keyboard, and not with a QShortcut like the other keys:
// most pages bring a shortcut of their own for the same keys (back, inside
// the page), and when Qt finds two shortcuts for one key it runs neither.
bool Window::eventFilter(QObject *watched, QEvent *event)
{
    if ((event->type() == QEvent::ShortcutOverride || event->type() == QEvent::KeyPress) && m_stack->currentWidget() == m_page && isActiveWindow()) {
        auto key = static_cast<QKeyEvent *>(event);
        const int backKey = layoutDirection() == Qt::LeftToRight ? Qt::Key_Left : Qt::Key_Right;
        if (key->key() == backKey && key->modifiers() == Qt::AltModifier) {
            // First Qt asks whether the key is spoken for (yes), then it
            // sends the key itself.
            if (event->type() == QEvent::KeyPress) {
                goBack();
            }
            event->accept();
            return true;
        }
    }
    return QWidget::eventFilter(watched, event);
}

void Window::closeEvent(QCloseEvent *event)
{
    if (!m_page->leave()) {
        event->ignore();
        return;
    }
    QWidget::closeEvent(event);
}

void Window::paintEvent(QPaintEvent *)
{
    // The thin line between the sidebar and the rest.
    QPainter painter(this);
    const int x = layoutDirection() == Qt::LeftToRight ? sidebarWidth : width() - sidebarWidth - 1;
    painter.fillRect(QRect(x, 0, 1, height()), Look::line(palette()));
}

void Window::changeEvent(QEvent *event)
{
    // Light to dark or back: everything here is drawn from the desktop's
    // colours, so drawing again is all it takes.
    if (event->type() == QEvent::PaletteChange) {
        update();
    }
    QWidget::changeEvent(event);
}
