/*
    One pinned app: a large icon with its name underneath.
*/
import QtQuick
import org.kde.plasma.components as PlasmaComponents
import org.kde.kirigami as Kirigami

Item {
    id: tile

    property string text
    property var icon
    property bool current: false

    signal activated()
    signal menuRequested()

    Accessible.role: Accessible.Button
    Accessible.name: text
    Accessible.onPressAction: activated()

    Rectangle {
        anchors.fill: parent
        anchors.margins: Kirigami.Units.smallSpacing / 2
        radius: Kirigami.Units.cornerRadius * 1.5
        color: Kirigami.Theme.highlightColor
        opacity: mouse.pressed ? 0.28 : mouse.containsMouse || tile.current ? 0.16 : 0
        Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
    }

    Kirigami.Icon {
        id: picture
        anchors.top: parent.top
        anchors.topMargin: Kirigami.Units.largeSpacing
        anchors.horizontalCenter: parent.horizontalCenter
        width: Kirigami.Units.iconSizes.large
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
        onClicked: mouse => {
            if (mouse.button === Qt.RightButton) {
                tile.menuRequested();
            } else {
                tile.activated();
            }
        }
    }
}
