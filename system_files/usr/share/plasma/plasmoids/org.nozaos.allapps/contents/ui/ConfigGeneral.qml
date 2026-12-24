/*
    The settings of the All apps popup: a right-click on its button.
*/
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCMUtils
import org.nozaos.menus as Menus

KCMUtils.SimpleKCM {
    id: page

    signal configurationChanged()

    function saveConfig() {
        choices.save(mostUsedPart.shown, choices.folders);
    }

    Menus.MenuChoices {
        id: choices
    }

    Kirigami.FormLayout {
        Menus.MostUsedChoices {
            id: mostUsedPart
            Kirigami.FormData.label: i18n("Most used:")
            Kirigami.FormData.labelAlignment: Qt.AlignTop
            onChanged: page.configurationChanged()
            Component.onCompleted: shown = choices.mostUsed
        }
    }
}
