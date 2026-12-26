/*
    The Recycle Bin at the end of the dock in the NozaOS Minimal look.

    A click opens it, files dropped on it are deleted (they go into it), and a
    right-click offers to empty it, which asks first. KDE has such a widget
    too, but on a bar that one only shows a symbol in one colour.
*/
pragma ComponentBehavior: Bound

import QtCore
import QtQuick
import QtQuick.Layouts
import Qt.labs.folderlistmodel
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as P5Support

PlasmoidItem {
    id: root

    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    // The folder the bin of this account keeps its files in. (The bins of
    // other drives are shown when it is opened.)
    readonly property bool empty: files.count === 0
    readonly property string binPicture: empty ? "user-trash" : "user-trash-full"

    Plasmoid.icon: binPicture
    preferredRepresentation: fullRepresentation

    Plasmoid.contextualActions: [
        PlasmaCore.Action {
            text: i18n("Open")
            icon.name: "document-open-folder"
            onTriggered: root.open()
        },
        PlasmaCore.Action {
            text: i18n("Empty Recycle Bin")
            icon.name: "trash-empty"
            enabled: !root.empty
            // It asks first.
            onTriggered: root.start("/usr/libexec/nozaos-empty-recycle-bin")
        }
    ]

    function open() {
        start("dolphin --new-window trash:/");
    }

    // Starts a program and leaves it to run by itself.
    function start(command: string) {
        commands.connectSource(command + " > /dev/null 2>&1 &");
    }

    function quoted(text: string): string {
        return "'" + text.replace(/'/g, "'\\''") + "'";
    }

    // The same as deleting them in Files.
    function take(urls: var) {
        const names = urls.map(url => String(url)).filter(url => url.startsWith("file:"));
        if (names.length > 0) {
            start("kioclient move " + names.map(quoted).join(" ") + " trash:/");
        }
    }

    FolderListModel {
        id: files
        folder: StandardPaths.writableLocation(StandardPaths.GenericDataLocation) + "/Trash/files"
        showDirs: true
        showHidden: true
        showOnlyReadable: false
    }

    P5Support.DataSource {
        id: commands
        engine: "executable"
        onNewData: source => disconnectSource(source)
    }

    fullRepresentation: PlasmaCore.ToolTipArea {
        id: bin

        readonly property real gap: Kirigami.Units.largeSpacing

        Layout.minimumWidth: root.vertical ? 0 : height + gap
        Layout.maximumWidth: root.vertical ? Infinity : height + gap
        Layout.minimumHeight: root.vertical ? width + gap : 0
        Layout.maximumHeight: root.vertical ? width + gap : Infinity

        mainText: Plasmoid.title
        subText: root.empty ? i18n("It is empty") : i18n("Holds deleted files")

        // A thin line between the apps and the bin.
        Rectangle {
            x: root.vertical ? parent.width * 0.15 : 0
            y: root.vertical ? 0 : parent.height * 0.15
            width: root.vertical ? parent.width * 0.7 : 1
            height: root.vertical ? 1 : parent.height * 0.7
            color: Kirigami.Theme.textColor
            opacity: 0.18
        }

        Rectangle {
            anchors.fill: picture
            color: Kirigami.Theme.highlightColor
            opacity: drop.containsDrag ? 0.3 : 0
        }

        Kirigami.Icon {
            id: picture
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            width: Math.min(parent.width, parent.height)
            height: width
            source: root.binPicture
            active: mouse.containsMouse || drop.containsDrag
        }

        MouseArea {
            id: mouse
            anchors.fill: parent
            hoverEnabled: true
            activeFocusOnTab: true
            Accessible.role: Accessible.Button
            Accessible.name: Plasmoid.title
            Accessible.onPressAction: root.open()
            onClicked: root.open()
            Keys.onReturnPressed: root.open()
            Keys.onEnterPressed: root.open()
            Keys.onSpacePressed: root.open()
        }

        DropArea {
            id: drop
            anchors.fill: parent
            keys: ["text/uri-list"]
            onDropped: event => {
                root.take(event.urls);
                event.accept(Qt.CopyAction);
            }
        }
    }
}
