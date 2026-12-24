/*
    The right-click menu of an app, the same in the start menu and in the All
    apps popup: pin it to Start or to the taskbar, take it out of the most
    used apps, uninstall it.
*/
import QtQuick
import org.kde.plasma.extras as PlasmaExtras
import org.kde.kitemmodels as KItemModels

PlasmaExtras.Menu {
    id: menu

    // The list of all apps (a row of Kicker.RootModel).
    property var apps: null
    // The list the app was clicked in, when it is the most used one.
    property var mostUsed: null

    // The app the menu was opened on, and its place in the list of all apps
    // (-1 for one that is not in it).
    property string appId
    property int row: -1
    property bool pinned: false
    property bool canPinToTaskbar: false
    // The Store's name for an app that came from it; empty for the others,
    // which are part of the system and cannot be taken off.
    property string storeId

    // The Store was opened: the menu this one belongs to can close.
    signal storeOpened()

    placement: PlasmaExtras.Menu.RightPosedTopAlignedPopup

    function read(row: int, role: string): var {
        return apps.data(apps.index(row, 0), apps.KItemModels.KRoleNames.role(role));
    }

    // The place of an app in the list of all apps. The pinned browser is
    // "whatever browser is chosen" and has no id of an app, so it is found
    // by its name.
    function find(id: string, name: string): int {
        let named = -1;
        for (let row = 0; apps && row < apps.count; row++) {
            if (Match.appId(read(row, "favoriteId")) === id) {
                return row;
            }
            if (named < 0 && id.startsWith("preferred:") && apps.data(apps.index(row, 0), Qt.DisplayRole) === name) {
                named = row;
            }
        }
        return named;
    }

    function openFor(item: Item, id: string, name: string, usedList: var) {
        if (!id) {
            return;
        }
        appId = Match.appId(id);
        mostUsed = usedList;
        row = find(appId, name);
        pinned = Pins.has(appId);
        canPinToTaskbar = false;
        storeId = "";
        if (row >= 0) {
            // The list offers this itself when there is a taskbar and the
            // app is not on it yet.
            canPinToTaskbar = (read(row, "actionList") ?? []).some(action => action.actionId === "addToTaskManager");
            // Where the app's file is: .../flatpak/app/<id>/current/...
            storeId = /\/flatpak\/app\/([^\/]+)\//.exec(String(read(row, "url") ?? ""))?.[1] ?? "";
        }
        visualParent = item;
        openRelative();
    }

    PlasmaExtras.MenuItem {
        visible: Pins.list !== null
        text: menu.pinned ? i18nd("nozaos-menus", "Unpin from Start") : i18nd("nozaos-menus", "Pin to Start")
        icon: menu.pinned ? "window-unpin" : "window-pin"
        onClicked: Pins.toggle(menu.appId)
    }

    PlasmaExtras.MenuItem {
        visible: menu.canPinToTaskbar
        text: i18nd("nozaos-menus", "Pin to taskbar")
        icon: "window-pin"
        onClicked: menu.apps.trigger(menu.row, "addToTaskManager", null)
    }

    PlasmaExtras.MenuItem {
        visible: menu.mostUsed !== null
        text: i18nd("nozaos-menus", "Don't show in this list")
        icon: "view-hidden"
        onClicked: menu.mostUsed.forget(menu.appId)
    }

    PlasmaExtras.MenuItem {
        visible: menu.storeId.length > 0
        text: i18nd("nozaos-menus", "Uninstall")
        icon: "edit-delete"
        // Opens the Store on this app; its Remove button is there.
        onClicked: {
            Qt.openUrlExternally("appstream://" + menu.storeId);
            menu.storeOpened();
        }
    }
}
