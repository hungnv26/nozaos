// Registers this page with the Settings app. Everything the page shows and
// does is in ui/main.qml.
#include <KPluginFactory>
#include <KQuickConfigModule>

class LanguagePage : public KQuickConfigModule
{
    Q_OBJECT

public:
    LanguagePage(QObject *parent, const KPluginMetaData &data)
        : KQuickConfigModule(parent, data)
    {
        // The page acts at once; it has nothing to apply or reset.
        setButtons(NoAdditionalButton);
    }
};

K_PLUGIN_CLASS_WITH_JSON(LanguagePage, "kcm_nozaos_language.json")

#include "page.moc"
