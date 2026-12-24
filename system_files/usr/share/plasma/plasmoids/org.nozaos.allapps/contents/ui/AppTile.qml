/*
    One app in the grid: its icon with its name underneath.
*/
import QtQuick
import org.kde.plasma.components as PlasmaComponents
import org.kde.kirigami as Kirigami

Item {
    id: tile

    property string text
    property var icon
    // The one Enter opens.
    property bool current: false

    signal activated()
    signal menuRequested()
    signal hovered(point position)

    Accessible.role: Accessible.Button
    Accessible.name: text
    Accessible.onPressAction: activated()

    Rectangle {
        anchors.fill: parent
        anchors.margins: Kirigami.Units.smallSpacing
        radius: Kirigami.Units.cornerRadius * 2
        color: Kirigami.Theme.textColor
        opacity: mouse.pressed ? 0.26 : tile.current ? 0.16 : 0
        Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
    }

    Kirigami.Icon {
        id: picture
        anchors.top: parent.top
        anchors.topMargin: Kirigami.Units.gridUnit
        anchors.horizontalCenter: parent.horizontalCenter
        width: Kirigami.Units.iconSizes.huge
        height: width
        source: tile.icon
    }

    PlasmaComponents.Label {
        anchors.top: picture.bottom
        anchors.topMargin: Kirigami.Units.largeSpacing
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.leftMargin: Kirigami.Units.largeSpacing
        anchors.rightMargin: Kirigami.Units.largeSpacing
        text: tile.text
        textFormat: Text.PlainText
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignTop
        wrapMode: Text.Wrap
        maximumLineCount: 2
        elide: Text.ElideRight
    }

    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onPositionChanged: mouse => tile.hovered(mapToGlobal(mouse.x, mouse.y))
        onClicked: mouse => {
            if (mouse.button === Qt.RightButton) {
                tile.menuRequested();
            } else {
                tile.activated();
            }
        }
    }
}
