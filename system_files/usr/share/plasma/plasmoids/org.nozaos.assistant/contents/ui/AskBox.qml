/*
    What the assistant shows on the taskbar: a box to type a question into,
    "Ask NozaOS…". Enter opens the panel with the question already asked.

    Where there is no room for a box (a narrow screen, or a taskbar that
    stands on its side) it is the button it used to be; a click opens the
    panel.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

Item {
    id: box

    // The widget this belongs to (main.qml).
    required property var assistant

    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    // A 1366-wide screen has no room for it beside the open apps.
    readonly property bool wide: !vertical && Screen.width >= Kirigami.Units.gridUnit * 78
    readonly property real boxWidth: Kirigami.Units.gridUnit * 13

    Layout.minimumWidth: wide ? boxWidth : (vertical ? 0 : height)
    Layout.preferredWidth: Layout.minimumWidth
    Layout.maximumWidth: wide ? boxWidth : (vertical ? Infinity : height)
    Layout.minimumHeight: vertical ? width : 0
    Layout.maximumHeight: vertical ? width : Infinity

    // A taskbar does not take the keyboard unless a widget on it says that
    // it is being typed into; only then can the field have it.
    function type() {
        Plasmoid.status = PlasmaCore.Types.AcceptingInputStatus;
        field.forceActiveFocus(Qt.MouseFocusReason);
    }

    function submit() {
        const question = field.text.trim();
        field.clear();
        if (question === "")
            box.assistant.expanded = true;
        else
            box.assistant.handle({ "ask": question });
    }

    // The button.
    PlasmaCore.ToolTipArea {
        anchors.fill: parent
        visible: !box.wide
        mainText: Plasmoid.title
        subText: i18n("Ask a question about this PC")

        MouseArea {
            id: buttonMouse
            anchors.fill: parent
            hoverEnabled: true
            Accessible.role: Accessible.Button
            Accessible.name: Plasmoid.title
            onClicked: box.assistant.expanded = !box.assistant.expanded

            Kirigami.Icon {
                anchors.fill: parent
                source: Plasmoid.icon
                active: buttonMouse.containsMouse
            }
        }
    }

    // The box.
    Rectangle {
        id: frame

        anchors.fill: parent
        anchors.topMargin: Math.round(parent.height * 0.16)
        anchors.bottomMargin: Math.round(parent.height * 0.16)
        visible: box.wide
        radius: height / 2
        color: Qt.alpha(Kirigami.Theme.textColor, field.activeFocus || frameHover.hovered ? 0.1 : 0.06)
        border.width: 1
        border.color: field.activeFocus ? Kirigami.Theme.highlightColor : Qt.alpha(Kirigami.Theme.textColor, 0.18)

        HoverHandler {
            id: frameHover
        }

        // A click anywhere in the frame is a click in the field.
        MouseArea {
            anchors.fill: parent
            onPressed: box.type()
        }

        Kirigami.Icon {
            id: picture
            anchors.left: parent.left
            anchors.leftMargin: Kirigami.Units.largeSpacing
            anchors.verticalCenter: parent.verticalCenter
            width: Kirigami.Units.iconSizes.small
            height: width
            source: Plasmoid.icon
        }

        PlasmaComponents.TextField {
            id: field

            anchors.left: picture.right
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            anchors.leftMargin: Kirigami.Units.smallSpacing
            anchors.rightMargin: Kirigami.Units.largeSpacing
            background: null
            placeholderText: i18n("Ask NozaOS…")
            Accessible.name: placeholderText

            onPressed: box.type()
            onActiveFocusChanged: {
                if (!activeFocus)
                    Plasmoid.status = PlasmaCore.Types.PassiveStatus;
            }
            Keys.onReturnPressed: box.submit()
            Keys.onEnterPressed: box.submit()
            Keys.onEscapePressed: {
                clear();
                focus = false;
            }
        }
    }
}
