/*
    The settings of the start menu: a right-click on the start button.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCMUtils
import org.nozaos.menus as Menus

KCMUtils.SimpleKCM {
    id: page

    // The folders that are ticked.
    property var ticked: []

    signal configurationChanged()

    function saveConfig() {
        choices.save(mostUsedPart.shown, choices.allFolders.filter(name => ticked.includes(name)));
    }

    Menus.MenuChoices {
        id: choices
    }

    Places {
        id: places
    }

    Kirigami.FormLayout {
        Menus.MostUsedChoices {
            id: mostUsedPart
            Kirigami.FormData.label: i18n("Most used:")
            Kirigami.FormData.labelAlignment: Qt.AlignTop
            onChanged: page.configurationChanged()
            Component.onCompleted: shown = choices.mostUsed
        }

        Item {
            Kirigami.FormData.isSection: true
        }

        ColumnLayout {
            Kirigami.FormData.label: i18n("Beside the power button:")
            Kirigami.FormData.labelAlignment: Qt.AlignTop

            Repeater {
                model: choices.allFolders

                delegate: QQC2.CheckBox {
                    required property string modelData

                    text: places.all[modelData].name
                    checked: page.ticked.includes(modelData)
                    onToggled: {
                        page.ticked = checked ? page.ticked.concat([modelData]) : page.ticked.filter(name => name !== modelData);
                        page.configurationChanged();
                    }
                }
            }
        }
    }

    Component.onCompleted: ticked = choices.folders.slice()
}
