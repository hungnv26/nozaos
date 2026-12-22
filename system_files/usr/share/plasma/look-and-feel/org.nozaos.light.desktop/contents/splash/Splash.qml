// Shown between the login screen and the desktop.
import QtQuick

Rectangle {
    id: root
    color: "#020a1c"

    // Set by the session as it starts up; not used, but it has to exist.
    property int stage

    Image {
        id: logo
        anchors.centerIn: parent
        source: "/usr/share/nozaos/logos/nozaos-logo-horizontal-dark.svg"
        // The logo file is 2251 by 489.
        width: Math.min(root.width * 0.24, 460)
        height: width * 489 / 2251
        sourceSize: Qt.size(920, 200)
        fillMode: Image.PreserveAspectFit
        smooth: true
    }

    // Three dots that pulse in turn, as a sign of progress.
    Row {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: logo.bottom
        anchors.topMargin: 56
        spacing: 12

        Repeater {
            model: 3

            Rectangle {
                id: dot
                required property int index
                width: 10
                height: 10
                radius: 5
                color: "#2a97ff"
                opacity: 0.25

                SequentialAnimation on opacity {
                    loops: Animation.Infinite
                    PauseAnimation { duration: dot.index * 200 }
                    NumberAnimation { to: 1; duration: 350 }
                    NumberAnimation { to: 0.25; duration: 350 }
                    PauseAnimation { duration: (2 - dot.index) * 200 + 250 }
                }
            }
        }
    }
}
