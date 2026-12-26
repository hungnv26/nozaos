/*
    One app as a tile: its icon with its name underneath. The start menu and
    the All apps popup both draw their apps with it.
*/
import QtQuick
import org.kde.plasma.components as PlasmaComponents
import org.kde.kirigami as Kirigami

Item {
    id: tile

    property string text
    property var icon
    property real iconSize: Kirigami.Units.iconSizes.large
    // The one Enter opens, in a list that has such a mark.
    property bool current: false
    // False where the app under the pointer becomes the current one, so that
    // it is not highlighted twice over.
    property bool hoverHighlight: true

    signal activated()
    signal menuRequested()
    // The pointer is over this tile, at this place on the screen.
    signal hovered(point position)

    Accessible.role: Accessible.Button
    Accessible.name: text
    Accessible.onPressAction: activated()

    Rectangle {
        anchors.fill: parent
        anchors.margins: Kirigami.Units.smallSpacing / 2
        radius: Look.corner(Kirigami.Units.cornerRadius * 1.5)
        color: Kirigami.Theme.highlightColor
        opacity: mouse.pressed ? 0.28 : (tile.hoverHighlight && mouse.containsMouse) || tile.current ? 0.16 : 0
        Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
    }

    Kirigami.Icon {
        id: picture
        anchors.top: parent.top
        anchors.topMargin: Kirigami.Units.largeSpacing
        anchors.horizontalCenter: parent.horizontalCenter
        width: tile.iconSize
        height: width
        source: tile.icon
    }

    PlasmaComponents.Label {
        anchors.top: picture.bottom
        anchors.topMargin: Kirigami.Units.smallSpacing
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.leftMargin: Kirigami.Units.smallSpacing
        anchors.rightMargin: Kirigami.Units.smallSpacing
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
        onPositionChanged: mouse => tile.hovered(tile.mapToGlobal(mouse.x, mouse.y))
        onClicked: mouse => {
            if (mouse.button === Qt.RightButton) {
                tile.menuRequested();
            } else {
                tile.activated();
            }
        }
    }
}
