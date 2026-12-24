/*
    What is pinned to Start, for every menu that offers "Pin to Start".

    The list belongs to the start menu, which puts it here when it loads. All
    widgets of the desktop run in one program and share this object. Without a
    start menu there is no list, and the menus do not offer it.
*/
pragma Singleton

import QtQuick

QtObject {
    // A Kicker.SimpleFavoritesModel.
    property var list: null

    function has(id: string): bool {
        return list !== null && list.isFavorite(id);
    }

    function toggle(id: string) {
        if (!list) {
            return;
        }
        if (list.isFavorite(id)) {
            list.removeFavorite(id);
        } else {
            list.addFavorite(id);
        }
    }
}
