/*
    The apps the person opens most, best first.

    The count is the desktop's own: the record behind its lists of recent
    files, kept on this PC (org.kde.plasma.private.kicker reads it). Only apps
    that are also in the list of all apps are shown; a settings page or a
    helper that was once started is not one.

    The list is made when refresh() is called, which a menu does as it opens,
    and stays as it is while the menu is open: nothing moves under the
    pointer.
*/
import QtQuick
import org.kde.kitemmodels as KItemModels
import org.kde.plasma.private.kicker as Kicker

QtObject {
    id: mostUsed

    // The list of all apps (a row of Kicker.RootModel); null until read.
    property var apps: null
    // False when the person has switched this part off.
    property bool wanted: true
    // How many to show, and below how many there is nothing to show yet.
    property int limit: 6
    readonly property int least: 3

    // [{id, name, icon}]
    property var entries: []
    readonly property bool shown: wanted && entries.length >= least

    readonly property Kicker.RecentUsageModel usage: Kicker.RecentUsageModel {
        shownItems: Kicker.RecentUsageModel.OnlyApps
        ordering: Kicker.RecentUsageModel.Popular
    }

    function idAt(model: var, row: int): string {
        return Match.appId(model.data(model.index(row, 0), model.KItemModels.KRoleNames.role("favoriteId")));
    }

    function rowOf(model: var, id: string): int {
        for (let row = 0; model && row < model.count; row++) {
            if (idAt(model, row) === id) {
                return row;
            }
        }
        return -1;
    }

    function refresh() {
        const found = [];
        if (wanted && apps) {
            const known = new Set();
            for (let row = 0; row < apps.count; row++) {
                known.add(idAt(apps, row));
            }
            for (let row = 0; row < usage.count && found.length < limit; row++) {
                const id = idAt(usage, row);
                if (known.has(id)) {
                    const place = usage.index(row, 0);
                    found.push({ id: id, name: usage.data(place, Qt.DisplayRole) ?? "", icon: usage.data(place, Qt.DecorationRole) });
                }
            }
        }
        entries = found;
    }

    function open(id: string) {
        const row = rowOf(usage, id);
        if (row >= 0) {
            usage.trigger(row, "", null);
        }
    }

    // Takes one app out of the record; it comes back when it is used again.
    function forget(id: string) {
        const row = rowOf(usage, id);
        if (row >= 0) {
            usage.trigger(row, "forget", null);
        }
        entries = entries.filter(entry => entry.id !== id);
    }
}
