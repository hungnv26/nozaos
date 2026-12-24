/*
    Settings > Windows apps.

    NozaOS runs Windows software through Wine, and manages it with the app
    Bottles. This page says whether both are in place and leads to the three
    things people do: open the manager, run an installer, and change how
    .exe files open.
*/
pragma ComponentBehavior: Bound

import QtCore
import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Dialogs
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.kde.plasma.plasma5support as P5Support

KCM.SimpleKCM {
    id: page

    // Opens the assistant, which is told which page this is.
    actions: [
        Kirigami.Action {
            text: i18n("Ask about this page")
            icon.name: "dialog-messages"
            onTriggered: assistantOpener.connectSource("nozaos-ai panel page '" + page.title.replace(/'/g, "'\\''") + "'")
        }
    ]

    P5Support.DataSource {
        id: assistantOpener
        engine: "executable"
        onNewData: (source, data) => disconnectSource(source)
    }

    // Filled in by the two commands below; empty until they answer.
    property string wineVersion: ""
    property bool wineChecked: false
    property bool managerInstalled: false
    property bool managerChecked: false

    readonly property string wineCommand: "wine --version"
    readonly property string managerCommand: "flatpak info com.usebottles.bottles > /dev/null 2>&1; echo $?"

    function run(command) {
        commands.connectSource(command);
    }

    P5Support.DataSource {
        id: commands
        engine: "executable"
        connectedSources: [page.wineCommand, page.managerCommand]
        onNewData: (source, data) => {
            disconnectSource(source);
            if (source === page.wineCommand) {
                page.wineVersion = data["exit code"] === 0 ? data.stdout.trim().replace(/^wine-/, "") : "";
                page.wineChecked = true;
            } else if (source === page.managerCommand) {
                page.managerInstalled = data.stdout.trim() === "0";
                page.managerChecked = true;
            }
        }
    }

    FileDialog {
        id: installerDialog
        title: i18n("Choose a Windows program or installer")
        currentFolder: StandardPaths.writableLocation(StandardPaths.DownloadLocation)
        nameFilters: [i18n("Windows programs (*.exe *.msi)"), i18n("All files (*)")]
        onAccepted: Qt.openUrlExternally(selectedFile)
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.AbstractCard {
            Layout.fillWidth: true

            contentItem: RowLayout {
                spacing: Kirigami.Units.largeSpacing

                Kirigami.Icon {
                    Layout.preferredWidth: Kirigami.Units.iconSizes.huge
                    Layout.preferredHeight: Kirigami.Units.iconSizes.huge
                    source: "nozaos-windows-apps"
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing

                    Kirigami.Heading {
                        Layout.fillWidth: true
                        level: 2
                        wrapMode: Text.WordWrap
                        text: !page.wineChecked ? i18n("Windows apps") : page.wineVersion !== "" ? i18n("Windows apps can run on this PC") : i18n("Windows apps cannot run on this PC yet")
                    }

                    QQC2.Label {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        text: !page.wineChecked ? "" : page.wineVersion !== "" ? i18n("Wine %1 is installed. Double-click a .exe or .msi file to run it.", page.wineVersion) : i18n("Wine, the part that runs them, was not found.")
                    }

                    QQC2.Label {
                        Layout.fillWidth: true
                        visible: page.managerChecked
                        wrapMode: Text.WordWrap
                        text: page.managerInstalled ? i18n("Bottles, the app that manages them, is installed.") : i18n("Bottles, the app that manages them, is not installed yet. NozaOS installs it in the background on a new PC; it is also in the Store.")
                    }
                }
            }
        }

        ActionRow {
            iconName: "nozaos-windows-apps"
            title: i18n("Manage Windows apps")
            detail: i18n("Open Bottles to install apps and games, keep them apart from each other, and change how each one runs.")
            buttonText: page.managerInstalled || !page.managerChecked ? i18n("Open") : i18n("Get it from the Store")
            onActivated: page.run("nozaos-windows-apps")
        }

        ActionRow {
            iconName: "document-open"
            title: i18n("Run a program or installer")
            detail: i18n("Choose a .exe or .msi file, for example a setup program from your Downloads folder.")
            buttonText: i18n("Choose a file…")
            available: page.wineVersion !== ""
            onActivated: installerDialog.open()
        }

        ActionRow {
            iconName: "preferences-desktop-default-applications"
            title: i18n("What opens .exe files")
            detail: i18n("Windows programs open with Wine. This can be changed under Default apps.")
            buttonText: i18n("Default apps")
            onActivated: page.run("systemsettings kcm_componentchooser")
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.largeSpacing
            visible: true
            type: Kirigami.MessageType.Information
            text: i18n("Not every Windows program works. Many apps and games do; some do not, among them games with anti-cheat that runs inside Windows itself, and some recent versions of large office and design suites.")
        }
    }

    // One row: what it is for, and a button.
    component ActionRow: Kirigami.AbstractCard {
        id: row

        property string iconName
        property string title
        property string detail
        property string buttonText
        property bool available: true
        signal activated

        Layout.fillWidth: true

        contentItem: RowLayout {
            spacing: Kirigami.Units.largeSpacing

            Kirigami.Icon {
                Layout.preferredWidth: Kirigami.Units.iconSizes.medium
                Layout.preferredHeight: Kirigami.Units.iconSizes.medium
                source: row.iconName
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing

                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 4
                    text: row.title
                }

                QQC2.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    opacity: 0.8
                    text: row.detail
                }
            }

            QQC2.Button {
                enabled: row.available
                text: row.buttonText
                onClicked: row.activated()
            }
        }
    }
}
