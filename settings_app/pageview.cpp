#include "pageview.h"

#include <KCModule>
#include <KCModuleLoader>
#include <KLocalizedString>

#include <QHBoxLayout>
#include <QLabel>
#include <QMessageBox>
#include <QPushButton>
#include <QScrollArea>
#include <QStyle>
#include <QToolButton>
#include <QVBoxLayout>

using namespace Qt::StringLiterals;

PageView::PageView(QWidget *parent)
    : QWidget(parent)
    , m_layout(new QVBoxLayout(this))
    , m_back(new QToolButton(this))
    , m_group(new QLabel(this))
    , m_name(new QLabel(this))
    , m_buttons(new QWidget(this))
    , m_apply(new QPushButton(QIcon::fromTheme(u"dialog-ok-apply"_s), i18n("Apply"), m_buttons))
    , m_reset(new QPushButton(QIcon::fromTheme(u"edit-undo"_s), i18n("Reset"), m_buttons))
    , m_defaults(new QPushButton(QIcon::fromTheme(u"document-revert"_s), i18n("Defaults"), m_buttons))
{
    m_layout->setContentsMargins(0, 0, 0, 0);
    m_layout->setSpacing(0);

    // The bar at the top: "<  System  ›  Display".
    auto bar = new QHBoxLayout;
    bar->setContentsMargins(12, 10, 16, 10);
    bar->setSpacing(8);
    m_back->setIcon(QIcon::fromTheme(layoutDirection() == Qt::RightToLeft ? u"go-next"_s : u"go-previous"_s));
    m_back->setText(i18n("Back"));
    m_back->setToolTip(i18n("Back"));
    m_back->setAccessibleName(i18n("Back"));
    m_back->setAutoRaise(true);
    m_back->setIconSize(QSize(22, 22));
    connect(m_back, &QToolButton::clicked, this, &PageView::backWanted);
    QFont larger = font();
    larger.setPointSizeF(larger.pointSizeF() * 1.25);
    m_group->setFont(larger);
    larger.setBold(true);
    m_name->setFont(larger);
    bar->addWidget(m_back);
    bar->addWidget(m_group);
    bar->addWidget(m_name);
    bar->addStretch(1);
    m_layout->addLayout(bar);

    // The buttons at the bottom. Which of them show depends on the page.
    auto row = new QHBoxLayout(m_buttons);
    row->setContentsMargins(style()->pixelMetric(QStyle::PM_LayoutLeftMargin),
                            style()->pixelMetric(QStyle::PM_LayoutTopMargin),
                            style()->pixelMetric(QStyle::PM_LayoutRightMargin),
                            style()->pixelMetric(QStyle::PM_LayoutBottomMargin));
    row->addWidget(m_defaults);
    row->addStretch(1);
    row->addWidget(m_reset);
    row->addWidget(m_apply);
    m_layout->addWidget(m_buttons);
    m_buttons->hide();

    connect(m_apply, &QPushButton::clicked, this, [this]() {
        if (m_module) {
            m_module->save();
        }
    });
    connect(m_reset, &QPushButton::clicked, this, [this]() {
        if (m_module) {
            m_module->load();
        }
    });
    connect(m_defaults, &QPushButton::clicked, this, [this]() {
        if (m_module) {
            m_module->defaults();
        }
    });
}

PageView::~PageView()
{
    close();
}

void PageView::open(const KPluginMetaData &plugin, const QString &group, const QString &name, const QStringList &arguments)
{
    close();
    m_page = plugin.pluginId();
    // KDE's information pages (processor, memory…) have nothing to apply,
    // yet say they want the buttons; KDE's own viewer for them shows none.
    m_onlyShows = plugin.fileName().contains("/kcms/kinfocenter/"_L1);
    // U+203A, the small ">" of a path of names.
    m_group->setText(group.isEmpty() ? QString() : group + u"  \u203A"_s);
    m_group->setVisible(!group.isEmpty());
    m_name->setText(name);

    // A page that is taller than the window scrolls; most bring their own
    // scrolling and never need this one.
    m_scroll = new QScrollArea(this);
    m_scroll->setWidgetResizable(true);
    m_scroll->setFrameShape(QFrame::NoFrame);
    m_scroll->viewport()->setAutoFillBackground(false);
    m_scroll->setFocusPolicy(Qt::NoFocus);
    m_layout->insertWidget(1, m_scroll, 1);

    m_module = KCModuleLoader::loadModule(plugin, m_scroll, QVariantList(arguments.begin(), arguments.end()));
    if (!m_module) {
        // Not expected: for a page it cannot load, the loader hands back a
        // page that says why.
        m_scroll->setWidget(new QLabel(i18n("This page could not be opened."), m_scroll));
        showButtons();
        return;
    }
    m_scroll->setWidget(m_module->widget());
    m_module->widget()->setAutoFillBackground(false);
    m_module->load();
    connect(m_module, &KCModule::needsSaveChanged, this, &PageView::showButtons);
    connect(m_module, &KCModule::buttonsChanged, this, &PageView::showButtons);
    connect(m_module, &KCModule::representsDefaultsChanged, this, &PageView::showButtons);
    showButtons();

    // Tab goes from the way back, through the page, to the buttons. The
    // page was made last, so Qt has it after the buttons: they are moved
    // to follow the last thing in the page that takes the keyboard.
    QWidget *last = nullptr;
    for (QWidget *next = m_scroll->nextInFocusChain(); next && next != m_scroll; next = next->nextInFocusChain()) {
        if (m_scroll->isAncestorOf(next) && next->focusPolicy() != Qt::NoFocus) {
            last = next;
        }
    }
    if (last) {
        setTabOrder(last, m_defaults);
        setTabOrder(m_defaults, m_reset);
        setTabOrder(m_reset, m_apply);
    }
    m_module->widget()->setFocus(Qt::OtherFocusReason);
}

void PageView::showButtons()
{
    KCModule::Buttons wanted = KCModule::NoAdditionalButton;
    bool changed = false;
    bool isDefault = true;
    if (m_module && !m_onlyShows) {
        wanted = m_module->buttons();
        changed = m_module->needsSave();
        isDefault = m_module->representsDefaults();
    }
    // Reset undoes what Apply has not yet done, so the two go together.
    m_apply->setVisible(wanted & KCModule::Apply);
    m_apply->setEnabled(changed);
    m_reset->setVisible(wanted & KCModule::Apply);
    m_reset->setEnabled(changed);
    m_defaults->setVisible(wanted & KCModule::Default);
    m_defaults->setEnabled(!isDefault);
    m_buttons->setVisible(wanted & (KCModule::Apply | KCModule::Default));
}

bool PageView::leave()
{
    // The question below is already on the screen (a second start of the
    // program asked for another page meanwhile, say): one answer at a time.
    if (m_asking) {
        return false;
    }
    if (m_module && m_module->needsSave()) {
        QMessageBox question(QMessageBox::Warning,
                             i18n("Settings"),
                             i18n("This page has changes that are not applied yet."),
                             QMessageBox::NoButton,
                             window());
        question.setInformativeText(i18n("Apply them, or leave the settings as they were?"));
        QPushButton *apply = question.addButton(i18n("Apply"), QMessageBox::AcceptRole);
        QPushButton *discard = question.addButton(i18n("Discard"), QMessageBox::DestructiveRole);
        QPushButton *stay = question.addButton(i18n("Cancel"), QMessageBox::RejectRole);
        question.setDefaultButton(apply);
        question.setEscapeButton(stay);
        m_asking = true;
        question.exec();
        m_asking = false;
        if (question.clickedButton() == apply) {
            m_module->save();
        } else if (question.clickedButton() != discard) {
            return false;
        }
    }
    close();
    return true;
}

void PageView::close()
{
    // The page first, then what it was shown in: some pages reach for their
    // own widgets while they are being taken down.
    delete m_module;
    m_module = nullptr;
    delete m_scroll;
    m_scroll = nullptr;
    m_page.clear();
    m_buttons->hide();
}

void PageView::tellPage(const QStringList &arguments)
{
    if (m_module) {
        Q_EMIT m_module->activationRequested(QVariantList(arguments.begin(), arguments.end()));
    }
}
