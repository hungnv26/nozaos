// Registers this page with the Settings app. Everything the page shows and
// does is in ui/main.qml.
#include <KPluginFactory>
#include <KQuickConfigModule>

class UpdatePage : public KQuickConfigModule
{
    Q_OBJECT

public:
    UpdatePage(QObject *parent, const KPluginMetaData &data)
        : KQuickConfigModule(parent, data)
    {
        // The page acts at once; it has nothing to apply or reset.
        setButtons(NoAdditionalButton);
    }
};

K_PLUGIN_CLASS_WITH_JSON(UpdatePage, "kcm_nozaos_update.json")

#include "page.moc"
