/*
    One line in a list of the start menu: an icon, a name and, under it, an
    optional note.
*/
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PlasmaComponents
import org.kde.kirigami as Kirigami

Item {
    id: row

    property string text
    property string note
    property var icon
    property bool current: false
    property bool large: false
    // False in lists that mark the line under the pointer as current
    // themselves, so that the line is not highlighted twice over.
    property bool hoverHighlight: true

    signal activated()
    signal menuRequested()
    // The pointer is over this line, at this place on the screen.
    signal hovered(point position)

    implicitHeight: (large ? Kirigami.Units.iconSizes.medium : Kirigami.Units.iconSizes.smallMedium)
                    + Kirigami.Units.largeSpacing * 2

    Accessible.role: Accessible.ListItem
    Accessible.name: text
    Accessible.description: note
    Accessible.onPressAction: activated()

    Rectangle {
        anchors.fill: parent
        anchors.topMargin: 1
        anchors.bottomMargin: 1
        radius: Look.corner(Kirigami.Units.cornerRadius * 1.5)
        color: Kirigami.Theme.highlightColor
        opacity: mouse.pressed ? 0.28 : (row.hoverHighlight && mouse.containsMouse) || row.current ? 0.16 : 0
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: Kirigami.Units.largeSpacing
        anchors.rightMargin: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.largeSpacing

        Kirigami.Icon {
            Layout.preferredWidth: row.large ? Kirigami.Units.iconSizes.medium : Kirigami.Units.iconSizes.smallMedium
            Layout.preferredHeight: Layout.preferredWidth
            source: row.icon
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0

            PlasmaComponents.Label {
                Layout.fillWidth: true
                text: row.text
                textFormat: Text.PlainText
                elide: Text.ElideRight
                maximumLineCount: 1
            }

            PlasmaComponents.Label {
                Layout.fillWidth: true
                visible: row.note.length > 0
                text: row.note
                textFormat: Text.PlainText
                elide: Text.ElideMiddle
                maximumLineCount: 1
                opacity: 0.65
                font: Kirigami.Theme.smallFont
            }
        }
    }

    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onPositionChanged: mouse => row.hovered(row.mapToGlobal(mouse.x, mouse.y))
        onClicked: mouse => {
            if (mouse.button === Qt.RightButton) {
                row.menuRequested();
            } else {
                row.activated();
            }
        }
    }
}
