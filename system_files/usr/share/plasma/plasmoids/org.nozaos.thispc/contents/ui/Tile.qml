/*
    One folder or drive in This PC: an icon with a name beside it and, for a
    drive, a bar showing how full it is.
*/
import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.nozaos.menus as Menus

QQC2.ItemDelegate {
    id: tile

    property string title
    property string subtitle
    property string iconName
    // How full the drive is, 0 to 1; below 0 shows no bar.
    property real fill: -1

    implicitHeight: Kirigami.Units.gridUnit * 4
    Accessible.name: subtitle === "" ? title : title + ", " + subtitle

    contentItem: RowLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.Icon {
            Layout.preferredWidth: Kirigami.Units.iconSizes.large
            Layout.preferredHeight: Kirigami.Units.iconSizes.large
            source: tile.iconName
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing

            QQC2.Label {
                Layout.fillWidth: true
                text: tile.title
                elide: Text.ElideRight
            }

            // Turns red when the drive is nearly full.
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: Kirigami.Units.smallSpacing * 2
                visible: tile.fill >= 0
                radius: Menus.Look.corner(2)
                color: Qt.alpha(Kirigami.Theme.textColor, 0.15)

                Rectangle {
                    width: parent.width * Math.min(1, Math.max(0, tile.fill))
                    height: parent.height
                    radius: parent.radius
                    color: tile.fill > 0.9 ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.highlightColor
                }
            }

            QQC2.Label {
                Layout.fillWidth: true
                visible: tile.subtitle !== ""
                text: tile.subtitle
                elide: Text.ElideRight
                opacity: 0.7
                font: Kirigami.Theme.smallFont
            }
        }
    }
}
