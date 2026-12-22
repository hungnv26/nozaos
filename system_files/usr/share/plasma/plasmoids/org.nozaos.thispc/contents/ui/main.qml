/*
    This PC: the user's folders and the computer's drives in one window.

    It is opened by the "This PC" icon on the desktop and in the start menu
    (nozaos-this-pc), which shows this widget in a window of its own. A click
    on a folder or drive opens it in Files.

    The drives come from "lsblk", read again every few seconds so that a USB
    stick shows up when it is plugged in. A drive that is not opened yet (a
    stick just plugged in) is opened first and then shown.
*/
pragma ComponentBehavior: Bound

import QtCore
import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as P5Support

PlasmoidItem {
    id: root

    // One entry per drive: { name, detail, icon, path, device, used, size }.
    property var drives: []

    readonly property string listCommand: "lsblk --json --bytes --output NAME,PATH,TYPE,LABEL,SIZE,FSTYPE,MOUNTPOINTS,FSUSED,FSAVAIL,RM,HOTPLUG,MODEL"
    readonly property var folders: [
        { name: i18n("Desktop"), icon: "user-desktop", place: StandardPaths.DesktopLocation },
        { name: i18n("Documents"), icon: "folder-documents", place: StandardPaths.DocumentsLocation },
        { name: i18n("Downloads"), icon: "folder-download", place: StandardPaths.DownloadLocation },
        { name: i18n("Music"), icon: "folder-music", place: StandardPaths.MusicLocation },
        { name: i18n("Pictures"), icon: "folder-pictures", place: StandardPaths.PicturesLocation },
        { name: i18n("Videos"), icon: "folder-videos", place: StandardPaths.MoviesLocation }
    ]

    preferredRepresentation: fullRepresentation
    // The size the window opens at, and the smallest it can be made.
    Layout.minimumWidth: Kirigami.Units.gridUnit * 26
    Layout.minimumHeight: Kirigami.Units.gridUnit * 18
    Layout.preferredWidth: Kirigami.Units.gridUnit * 46
    Layout.preferredHeight: Kirigami.Units.gridUnit * 30
    width: Layout.preferredWidth
    height: Layout.preferredHeight
    Plasmoid.title: i18n("This PC")

    function sizeText(bytes) {
        const units = ["B", "KB", "MB", "GB", "TB"];
        let value = bytes;
        let unit = 0;
        while (value >= 1024 && unit < units.length - 1) {
            value /= 1024;
            unit += 1;
        }
        return (value >= 100 || unit === 0 ? Math.round(value) : value.toFixed(1)) + " " + units[unit];
    }

    // The partition NozaOS itself is on. It is mounted in several places at
    // once (/sysroot, /var, /etc and more).
    function isSystem(part) {
        return part.mountpoints.includes("/sysroot") || part.mountpoints.includes("/");
    }

    // The file systems people keep files on. Swap and the partitions the PC
    // starts from are left out.
    function isUsable(part) {
        const kinds = ["ext4", "ext3", "ext2", "btrfs", "xfs", "vfat", "exfat", "ntfs", "ntfs3", "f2fs", "iso9660", "udf"];
        if (!kinds.includes(part.fstype))
            return false;
        if (isSystem(part))
            return true;
        if (part.mountpoints.some(point => point === "/boot" || (point ?? "").endsWith("/boot/efi")))
            return false;
        return part.size >= 64 * 1024 * 1024;
    }

    function driveFrom(part, disk) {
        const points = part.mountpoints.filter(point => point !== null);
        const isSystem = root.isSystem(part);
        const removable = disk.rm || disk.hotplug;
        let path = "";
        if (isSystem)
            path = "/";
        else if (points.length > 0)
            path = points[0];

        let name = part.label;
        if (!name)
            name = isSystem ? i18n("System disk") : removable ? i18n("USB drive") : i18n("Local disk");

        let detail;
        if (part.fsavail !== null && part.fsused !== null) {
            detail = i18n("%1 free of %2", sizeText(Number(part.fsavail)), sizeText(Number(part.fsavail) + Number(part.fsused)));
        } else {
            detail = sizeText(part.size);
        }

        return {
            name: name,
            detail: detail,
            icon: removable ? "drive-removable-media" : "drive-harddisk",
            path: path,
            device: part.path,
            used: part.fsused === null ? -1 : Number(part.fsused),
            size: part.fsused === null ? 0 : Number(part.fsused) + Number(part.fsavail)
        };
    }

    function readDrives(text) {
        let found = [];
        let disks;
        try {
            disks = JSON.parse(text).blockdevices;
        } catch (error) {
            return;
        }
        for (const disk of disks) {
            if (disk.type !== "disk" && disk.type !== "rom")
                continue;
            // A disk is either split into partitions or holds files directly.
            const parts = disk.children ?? [disk];
            for (const part of parts) {
                // An encrypted partition shows its files one level down.
                const holders = part.fstype === "crypto_LUKS" ? (part.children ?? []) : [part];
                for (const holder of holders) {
                    if (isUsable(holder))
                        found.push(driveFrom(holder, disk));
                }
            }
        }
        // The system disk first, then the rest as lsblk lists them.
        found.sort((a, b) => (b.path === "/") - (a.path === "/"));
        drives = found;
    }

    function openFolder(path) {
        Qt.openUrlExternally("file://" + path);
    }

    function openDrive(drive) {
        if (drive.path !== "") {
            openFolder(drive.path);
        } else {
            // Not opened yet: have the system open it, then show it.
            commands.connectSource("udisksctl mount --block-device '" + drive.device + "' --no-user-interaction && xdg-open \"$(findmnt --noheadings --first-only --output TARGET '" + drive.device + "')\"");
        }
    }

    P5Support.DataSource {
        id: commands
        engine: "executable"
        connectedSources: [root.listCommand]
        interval: 4000
        onNewData: (source, data) => {
            if (source === root.listCommand) {
                root.readDrives(data.stdout);
            } else {
                // A one-off command (opening a drive) has finished.
                disconnectSource(source);
            }
        }
    }

    fullRepresentation: QQC2.ScrollView {
        id: view

        Layout.minimumWidth: root.Layout.minimumWidth
        Layout.minimumHeight: root.Layout.minimumHeight
        Layout.preferredWidth: root.Layout.preferredWidth
        Layout.preferredHeight: root.Layout.preferredHeight

        contentWidth: availableWidth
        QQC2.ScrollBar.horizontal.policy: QQC2.ScrollBar.AlwaysOff
        background: Rectangle {
            color: Kirigami.Theme.backgroundColor
        }

        ColumnLayout {
            width: view.availableWidth
            spacing: Kirigami.Units.largeSpacing

            Kirigami.Heading {
                Layout.fillWidth: true
                Layout.margins: Kirigami.Units.largeSpacing
                Layout.bottomMargin: 0
                level: 4
                text: i18n("Folders")
            }

            GridLayout {
                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.largeSpacing
                Layout.rightMargin: Kirigami.Units.largeSpacing
                columns: Math.max(1, Math.floor(width / (Kirigami.Units.gridUnit * 12)))
                columnSpacing: Kirigami.Units.smallSpacing
                rowSpacing: Kirigami.Units.smallSpacing
                uniformCellWidths: true

                Repeater {
                    model: root.folders

                    Tile {
                        required property var modelData

                        Layout.fillWidth: true
                        title: modelData.name
                        iconName: modelData.icon
                        onClicked: root.openFolder(StandardPaths.writableLocation(modelData.place).toString().replace("file://", ""))
                    }
                }
            }

            Kirigami.Heading {
                Layout.fillWidth: true
                Layout.margins: Kirigami.Units.largeSpacing
                Layout.bottomMargin: 0
                level: 4
                text: i18n("Devices and drives")
            }

            GridLayout {
                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.largeSpacing
                Layout.rightMargin: Kirigami.Units.largeSpacing
                Layout.bottomMargin: Kirigami.Units.largeSpacing
                columns: Math.max(1, Math.floor(width / (Kirigami.Units.gridUnit * 12)))
                columnSpacing: Kirigami.Units.smallSpacing
                rowSpacing: Kirigami.Units.smallSpacing
                uniformCellWidths: true

                Repeater {
                    model: root.drives

                    Tile {
                        required property var modelData

                        Layout.fillWidth: true
                        title: modelData.name
                        subtitle: modelData.detail
                        iconName: modelData.icon
                        fill: modelData.used < 0 || modelData.size <= 0 ? -1 : modelData.used / modelData.size
                        onClicked: root.openDrive(modelData)
                    }
                }
            }
        }
    }
}
