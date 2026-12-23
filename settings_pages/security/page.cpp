// Registers this page with the Settings app. Everything the page shows and
// does is in ui/main.qml.
#include <KPluginFactory>
#include <KQuickConfigModule>

class SecurityPage : public KQuickConfigModule
{
    Q_OBJECT

public:
    SecurityPage(QObject *parent, const KPluginMetaData &data)
        : KQuickConfigModule(parent, data)
    {
        // The page acts at once; it has nothing to apply or reset.
        setButtons(NoAdditionalButton);
    }
};

K_PLUGIN_CLASS_WITH_JSON(SecurityPage, "kcm_nozaos_security.json")

#include "page.moc"
