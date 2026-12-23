// Registers this page with the Settings app. Everything the page shows and
// does is in ui/main.qml.
#include <KPluginFactory>
#include <KQuickConfigModule>

class AiPage : public KQuickConfigModule
{
    Q_OBJECT

public:
    AiPage(QObject *parent, const KPluginMetaData &data)
        : KQuickConfigModule(parent, data)
    {
        // The page has its own Save button; Settings adds none.
        setButtons(NoAdditionalButton);
    }
};

K_PLUGIN_CLASS_WITH_JSON(AiPage, "kcm_nozaos_ai.json")

#include "page.moc"
