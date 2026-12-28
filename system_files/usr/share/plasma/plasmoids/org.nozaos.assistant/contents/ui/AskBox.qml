/*
    What the assistant shows on the taskbar: a box to type a question into,
    "Ask NozaOS…". Enter opens the panel with the question already asked. The
    picture at its left end is a button: a click opens the panel, or closes it.

    Where there is no room for a box (a narrow screen, or a taskbar that
    stands on its side) it is the button it used to be; a click opens the
    panel.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.kirigami as Kirigami
import org.nozaos.menus as Menus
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

    // The field has the cursor, and the keyboard is with the taskbar.
    readonly property bool typing: field.activeFocus && Window.active

    // A taskbar does not take the keyboard unless a widget on it says that
    // it is being typed into; only then can the field have it. It listens
    // for the change, so the word is taken back first: said twice in a row,
    // the second one would go unheard, and what is typed would go to
    // whatever had the keyboard before, with the cursor blinking here.
    function type() {
        if (typing)
            return;
        Plasmoid.status = PlasmaCore.Types.PassiveStatus;
        Plasmoid.status = PlasmaCore.Types.AcceptingInputStatus;
        field.forceActiveFocus(Qt.MouseFocusReason);
    }

    // Gives the keyboard back. Always before the panel opens: the desktop
    // notes this state then and restores it when the panel closes, and the
    // taskbar would take the keyboard again with nobody typing.
    function release() {
        field.focus = false;
        Plasmoid.status = PlasmaCore.Types.PassiveStatus;
    }

    Window.onActiveChanged: {
        // Another window was clicked, or opened.
        if (!Window.active && field.activeFocus)
            release();
    }

    // Opens the panel, or closes it. It closes by itself as soon as the
    // taskbar is pressed, so what counts is how it was before that.
    component PanelButton: MouseArea {
        property bool wasOpen: false

        hoverEnabled: true
        Accessible.role: Accessible.Button
        Accessible.name: Plasmoid.title
        Accessible.onPressAction: box.toggle(box.assistant.expanded)
        onPressed: wasOpen = box.assistant.expanded
        onClicked: box.toggle(wasOpen)
    }

    function toggle(wasOpen) {
        release();
        box.assistant.expanded = !wasOpen;
    }

    function submit() {
        opening.question = field.text.trim();
        field.clear();
        release();
        opening.restart();
    }

    // The panel closes when it loses the keyboard. Opened at the moment the
    // box gives the keyboard back, it lost it again before it was seen, and
    // the answer came with nothing on the screen. So the box goes first.
    Timer {
        id: opening

        property string question: ""

        interval: 150
        onTriggered: {
            if (question === "")
                box.assistant.expanded = true;
            else
                box.assistant.handle({ "ask": question });
        }
    }

    // The button.
    PlasmaCore.ToolTipArea {
        anchors.fill: parent
        visible: !box.wide
        mainText: Plasmoid.title
        subText: i18n("Ask a question about this PC")

        PanelButton {
            id: buttonMouse
            anchors.fill: parent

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
        radius: Menus.Look.corner(height / 2)
        color: Qt.alpha(Kirigami.Theme.textColor, box.typing || frameHover.hovered ? 0.1 : 0.06)
        border.width: 1
        border.color: box.typing ? Kirigami.Theme.highlightColor : Qt.alpha(Kirigami.Theme.textColor, 0.18)

        HoverHandler {
            id: frameHover
        }

        // A click anywhere in the frame is a click in the field.
        MouseArea {
            anchors.fill: parent
            onPressed: box.type()
        }

        // The picture, a button of its own.
        PlasmaCore.ToolTipArea {
            id: picture
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            anchors.margins: 2
            width: Math.round(height * 1.25)
            mainText: Plasmoid.title
            subText: box.assistant.expanded ? i18n("Close the chat") : i18n("Open the chat")

            PanelButton {
                id: pictureMouse
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor

                Rectangle {
                    anchors.fill: parent
                    radius: Menus.Look.corner(height / 2)
                    color: Qt.alpha(Kirigami.Theme.highlightColor,
                        pictureMouse.pressed || box.assistant.expanded ? 0.45 : pictureMouse.containsMouse ? 0.35 : 0.18)
                }

                Kirigami.Icon {
                    anchors.centerIn: parent
                    width: Kirigami.Units.iconSizes.small
                    height: width
                    source: Plasmoid.icon
                    active: pictureMouse.containsMouse
                }
            }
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
                if (!activeFocus && !box.assistant.expanded)
                    Plasmoid.status = PlasmaCore.Types.PassiveStatus;
            }
            Keys.onReturnPressed: box.submit()
            Keys.onEnterPressed: box.submit()
            Keys.onEscapePressed: {
                clear();
                box.release();
            }
        }
    }
}
