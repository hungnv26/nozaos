/*
    What the person chose for the two menus, kept in one file
    (~/.config/nozaos-menusrc), so that a choice made in the start menu's
    settings holds for the All apps popup too.

    Nothing here follows the file by itself: a menu calls load() each time it
    opens.
*/
import QtQuick
import QtCore

QtObject {
    id: choices

    // Whether the apps opened most have a part of their own.
    property bool mostUsed: true
    // The folders beside the power button, in this order.
    property var folders: standardFolders

    readonly property var standardFolders: ["documents", "downloads", "pictures", "settings"]
    readonly property var allFolders: ["documents", "downloads", "pictures", "music", "videos", "settings"]

    readonly property Settings file: Settings {
        location: StandardPaths.writableLocation(StandardPaths.GenericConfigLocation) + "/nozaos-menusrc"
        category: "Menus"
    }

    function load() {
        file.sync();
        mostUsed = String(file.value("mostUsed", "true")) !== "false";
        const kept = file.value("folders", undefined);
        if (kept === undefined || kept === null) {
            folders = standardFolders;
        } else {
            // A list of one is read back as plain text, an empty one as "".
            const names = String(kept).split(",").map(name => name.trim());
            folders = allFolders.filter(name => names.includes(name));
        }
    }

    function save(showMostUsed: bool, shownFolders: var) {
        file.setValue("mostUsed", showMostUsed ? "true" : "false");
        file.setValue("folders", shownFolders.join(","));
        file.sync();
        load();
    }

    Component.onCompleted: load()
}
