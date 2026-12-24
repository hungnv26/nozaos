/*
    The part of the two menus' settings that is about the most used apps:
    whether they are shown, and forgetting what was counted.
*/
import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.private.kicker as Kicker

ColumnLayout {
    id: part

    property alias shown: box.checked
    signal changed()

    spacing: Kirigami.Units.smallSpacing

    Kicker.RecentUsageModel {
        id: usedApps
        shownItems: Kicker.RecentUsageModel.OnlyApps
    }

    Kicker.RecentUsageModel {
        id: usedFiles
        shownItems: Kicker.RecentUsageModel.OnlyDocs
    }

    QQC2.CheckBox {
        id: box
        text: i18nd("nozaos-menus", "Show the apps I use most")
        onToggled: part.changed()
    }

    QQC2.Label {
        Layout.fillWidth: true
        Layout.maximumWidth: Kirigami.Units.gridUnit * 26
        wrapMode: Text.Wrap
        opacity: 0.75
        text: i18nd("nozaos-menus", "In the start menu and in All apps. What you use is counted on this PC and stays on it.")
    }

    QQC2.Button {
        Layout.topMargin: Kirigami.Units.largeSpacing
        icon.name: "edit-clear-history"
        text: i18nd("nozaos-menus", "Clear most used apps and recent files")
        enabled: usedApps.count > 0 || usedFiles.count > 0
        onClicked: {
            usedApps.trigger(0, "forgetAll", null);
            usedFiles.trigger(0, "forgetAll", null);
        }
    }
}
