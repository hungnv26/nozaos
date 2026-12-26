/*
    A small list that opens above the bottom row of the start menu: the power
    choices, and what can be done with the account.

    It takes the keyboard while it is open: the arrow keys mark a line, Enter
    chooses it, Esc closes the list.
*/
pragma ComponentBehavior: Bound

import QtQuick
import org.kde.kirigami as Kirigami
import org.nozaos.menus as Menus

Rectangle {
    id: list

    // [{ text, icon, run }]: "run" is a function.
    property var choices: []
    // The marked line; -1 until an arrow key or the pointer marks one.
    property int current: -1

    // The list wants to close: a line was chosen, or Esc pressed.
    signal finished()

    function step(by: int) {
        if (current < 0) {
            current = by > 0 ? 0 : choices.length - 1;
        } else {
            current = (current + by + choices.length) % choices.length;
        }
    }

    function run(index: int) {
        if (index >= 0 && index < choices.length) {
            const choice = choices[index];
            finished();
            choice.run();
        }
    }

    onVisibleChanged: {
        current = -1;
        if (visible) {
            forceActiveFocus();
        }
    }

    Keys.onDownPressed: step(1)
    Keys.onUpPressed: step(-1)
    Keys.onTabPressed: step(1)
    Keys.onBacktabPressed: step(-1)
    Keys.onReturnPressed: run(current)
    Keys.onEnterPressed: run(current)
    Keys.onSpacePressed: run(current)
    Keys.onEscapePressed: finished()

    width: Kirigami.Units.gridUnit * 14
    height: lines.implicitHeight + Kirigami.Units.smallSpacing * 2
    radius: Menus.Look.corner(Kirigami.Units.cornerRadius * 2)
    color: Kirigami.Theme.backgroundColor
    border.width: 1
    border.color: Qt.alpha(Kirigami.Theme.textColor, 0.2)

    // Swallows clicks between the lines, so they do not close the list.
    MouseArea {
        anchors.fill: parent
    }

    Column {
        id: lines
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: Kirigami.Units.smallSpacing

        Repeater {
            model: list.choices

            delegate: Menus.ListRow {
                required property int index
                required property var modelData

                width: lines.width
                text: modelData.text
                icon: modelData.icon
                current: list.current === index
                hoverHighlight: false
                onHovered: list.current = index
                onActivated: list.run(index)
            }
        }
    }
}
