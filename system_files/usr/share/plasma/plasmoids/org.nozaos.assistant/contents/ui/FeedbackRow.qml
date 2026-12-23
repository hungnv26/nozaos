/*
    "Helped" and "Did not help", under an answer or the result of a PC
    check-up. Once one of them is pressed, a line of thanks takes their
    place.

    What was pressed is kept on this PC by the AI core. When an answer
    helped with a problem, the core also keeps a short note about what
    worked, unless that is switched off in Settings > AI.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

RowLayout {
    id: row

    // "" until one of the two was pressed, then "helped" or "not_helped".
    property string given: ""
    // What to show in place of the buttons afterwards.
    property string thanks: ""

    signal chosen(bool helped)

    spacing: Kirigami.Units.smallSpacing

    PlasmaComponents.ToolButton {
        visible: row.given === ""
        text: i18n("Helped")
        font: Kirigami.Theme.smallFont
        onClicked: row.chosen(true)
    }

    PlasmaComponents.ToolButton {
        visible: row.given === ""
        text: i18n("Did not help")
        font: Kirigami.Theme.smallFont
        onClicked: row.chosen(false)
    }

    PlasmaComponents.Label {
        Layout.fillWidth: true
        visible: row.given !== ""
        text: row.thanks
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        font: Kirigami.Theme.smallFont
        opacity: 0.65
    }

    // Keeps the buttons to the left when the row is wider than they are.
    Item {
        Layout.fillWidth: true
        visible: row.given === ""
    }
}
