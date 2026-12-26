/*
    A question the assistant has to ask before it changes something: what is
    about to happen, with "Allow" and "Don't allow".

    The title and the detail are written by NozaOS, not by the AI model, and
    are shown exactly as they come: as plain text.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.nozaos.menus as Menus
import org.kde.plasma.components as PlasmaComponents

Rectangle {
    id: card

    required property int key
    required property string title
    required property string detail
    // The change needs administrator rights.
    required property bool admin
    // "" while the question is open, then "yes", "no" or, when it was never
    // answered, "none".
    required property string choice

    readonly property real pad: Kirigami.Units.largeSpacing

    signal answered(bool allow)

    implicitHeight: content.implicitHeight + 2 * pad
    height: implicitHeight
    radius: Menus.Look.corner(Kirigami.Units.cornerRadius * 2)
    color: Kirigami.Theme.backgroundColor
    border.width: 1
    border.color: choice === "" ? Kirigami.Theme.highlightColor : Qt.alpha(Kirigami.Theme.textColor, 0.2)

    ColumnLayout {
        id: content
        x: card.pad
        y: card.pad
        width: card.width - 2 * card.pad
        spacing: Kirigami.Units.smallSpacing

        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing

            Kirigami.Icon {
                Layout.alignment: Qt.AlignTop
                Layout.preferredWidth: Kirigami.Units.iconSizes.smallMedium
                Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
                source: "dialog-question"
            }

            PlasmaComponents.Label {
                Layout.fillWidth: true
                text: card.title
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.bold: true
            }
        }

        PlasmaComponents.Label {
            Layout.fillWidth: true
            visible: text !== ""
            text: card.detail
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
        }

        PlasmaComponents.Label {
            Layout.fillWidth: true
            visible: card.admin && card.choice === ""
            text: i18n("Your password will be asked for.")
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            opacity: 0.65
        }

        RowLayout {
            Layout.topMargin: Kirigami.Units.smallSpacing
            visible: card.choice === ""
            spacing: Kirigami.Units.smallSpacing

            PlasmaComponents.Button {
                text: i18n("Allow")
                icon.name: "dialog-ok"
                onClicked: card.answered(true)
            }

            PlasmaComponents.Button {
                text: i18n("Don't allow")
                icon.name: "dialog-cancel"
                onClicked: card.answered(false)
            }
        }

        PlasmaComponents.Label {
            Layout.fillWidth: true
            visible: card.choice !== ""
            text: card.choice === "yes" ? i18n("You allowed this.")
                : card.choice === "no" ? i18n("You did not allow this.")
                : i18n("This was not answered, so it was not done.")
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            opacity: 0.65
        }
    }
}
