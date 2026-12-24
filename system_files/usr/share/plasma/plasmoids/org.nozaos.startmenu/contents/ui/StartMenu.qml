/*
    What the start menu shows.

    Three views share the middle of the menu, and exactly one is visible:
      home     the pinned apps, the apps opened most, the files opened last, and
               the area for the Recycle Bin, This PC and NozaOS Tips
      apps     every installed app, A to Z, under a heading for each letter
      results  what the search found, while there is text in the search field

    The search field has the keyboard, and the arrow keys move the marked line
    of the results, which Enter opens. In the list of all apps the list itself
    has the keyboard: typing a letter goes to the apps that start with it. The
    two small lists above the bottom row (ChoiceList.qml) take the keyboard
    while they are open.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.extras as PlasmaExtras
import org.kde.kirigami as Kirigami
import org.kde.kirigamiaddons.components as KirigamiComponents
import org.kde.coreaddons as KCoreAddons
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.private.sessions as Sessions
import org.nozaos.menus as Menus

FocusScope {
    id: menu

    // The widget this menu belongs to (main.qml); it holds the lists.
    required property var launcher

    readonly property int columns: 6
    // Without the most used apps there is room for a third row.
    readonly property int pinnedRows: launcher.mostUsed.shown ? 2 : 3
    readonly property int recentColumns: 2
    readonly property real tileWidth: Kirigami.Units.gridUnit * 6
    readonly property real tileHeight: Kirigami.Units.gridUnit * 5
    readonly property real tileIcon: Kirigami.Units.gridUnit * 2.25
    readonly property real pad: Kirigami.Units.gridUnit * 1.25

    property bool showAllApps: false
    // The small list that is open: "power", "account" or none.
    property string openList: ""
    // A new version of NozaOS is downloaded and starts with the next restart.
    property bool updateWaits: false
    property bool recycleBinEmpty: true
    // When each recent file was opened: its path -> seconds since 1970.
    property var openedAt: ({})
    // The moment the menu was opened; the ages of the files count from it.
    property real now: Date.now()
    // Where the pointer was last seen; see pointerMoved().
    property point lastPointer
    property bool pointerSeen: false
    // What is in the search field, with the word still being put together by
    // an input method (Vietnamese Telex, for one): "text" alone lags a word
    // behind for someone typing that way.
    readonly property string typed: searchField.displayText
    readonly property bool searching: typed.length > 0
    readonly property string view: searching ? "results" : showAllApps ? "apps" : "home"

    readonly property string updateCommand: "test -e /run/ostree/staged-deployment && echo waits"
    readonly property string timesCommand: "/usr/libexec/nozaos-recent-times"
    // KDE keeps a note of whether it is empty, for the bins of all drives, but
    // only its own programs do. So the bin of the home folder is looked at too.
    readonly property string recycleBinCommand: "ls -A \"${XDG_DATA_HOME:-$HOME/.local/share}/Trash/files\" 2> /dev/null | head -n 1; kreadconfig6 --file trashrc --group Status --key Empty --default true"

    Layout.minimumWidth: columns * tileWidth + 2 * pad
    Layout.preferredWidth: Layout.minimumWidth
    Layout.maximumWidth: Layout.minimumWidth
    Layout.minimumHeight: Kirigami.Units.gridUnit * 38
    Layout.preferredHeight: Layout.minimumHeight
    Layout.maximumHeight: Layout.minimumHeight

    function reset() {
        searchField.text = "";
        showAllApps = false;
        openList = "";
        pointerSeen = false;
        now = Date.now();
        launcher.choices.load();
        launcher.mostUsed.refresh();
        commands.connectSource(updateCommand);
        commands.connectSource(timesCommand);
        commands.connectSource(recycleBinCommand);
        pinnedGrid.positionViewAtBeginning();
        takeKeyboard();
    }

    // Gives the keyboard to the part of the menu that is in use.
    function takeKeyboard() {
        if (view === "apps") {
            appsList.forceActiveFocus();
        } else {
            searchField.forceActiveFocus();
        }
    }

    function openAllApps() {
        showAllApps = true;
        appsList.currentIndex = 0;
        appsList.positionViewAtBeginning();
        takeKeyboard();
    }

    function leaveAllApps() {
        showAllApps = false;
        takeKeyboard();
    }

    function toggleList(name: string) {
        if (openList === name) {
            closeList();
        } else {
            openList = name;
        }
    }

    function closeList() {
        openList = "";
        takeKeyboard();
    }

    function close() {
        launcher.expanded = false;
    }

    // True if the pointer has moved since it was last seen. A list reports
    // the pointer whenever its lines move under it, also while the pointer
    // rests: a search result must not become the marked one, the one Enter
    // opens, just because it appeared under a pointer nobody is moving.
    function pointerMoved(position: point): bool {
        const moved = pointerSeen && (position.x !== lastPointer.x || position.y !== lastPointer.y);
        lastPointer = position;
        pointerSeen = true;
        return moved;
    }

    // Opens line `index` of `model`, then closes the menu.
    function run(model, index) {
        model.trigger(index, "", null);
        close();
    }

    // Starts a program that is not in one of the lists, then closes the menu.
    // It is left to run by itself: the same command is not taken a second time
    // while the first one lasts, and then the button would do nothing.
    function start(command: string) {
        commands.connectSource(command + " > /dev/null 2>&1 &");
        close();
    }

    function openPlace(name: string) {
        if (name === "settings") {
            start("systemsettings");
        } else {
            Qt.openUrlExternally(places.all[name].url);
            close();
        }
    }

    // "Pictures · 2 hours ago": the folder a recent file is in, and how long
    // ago it was opened.
    function recentNote(url: string, otherwise: string): string {
        if (!url.startsWith("file:///")) {
            return otherwise;
        }
        const path = decodeURIComponent(url.slice(7)).replace(/^\/var\/home\//, "/home/");
        const parts = path.split("/");
        // Right under /home/<name>.
        const folder = parts.length <= 4 && parts[1] === "home" ? i18n("Home") : parts[parts.length - 2];
        const opened = openedAt[path] ?? openedAt["/var" + path];
        return opened ? i18nc("a folder, and how long ago", "%1 · %2", folder, age(opened)) : folder;
    }

    function age(seconds: real): string {
        const minutes = Math.floor((now / 1000 - seconds) / 60);
        if (minutes < 1) {
            return i18n("just now");
        }
        if (minutes < 60) {
            return i18np("%1 minute ago", "%1 minutes ago", minutes);
        }
        const hours = Math.floor(minutes / 60);
        if (hours < 24) {
            return i18np("%1 hour ago", "%1 hours ago", hours);
        }
        const days = Math.floor(hours / 24);
        if (days < 7) {
            return i18np("%1 day ago", "%1 days ago", days);
        }
        return new Date(seconds * 1000).toLocaleDateString(Qt.locale(), Locale.ShortFormat);
    }

    // What other systems keep as icons on the desktop. The desktop of NozaOS
    // is empty, and these have an area of their own at the foot of the menu.
    readonly property var desktopPlaces: [
        { name: i18n("Recycle Bin"), icon: recycleBinEmpty ? "user-trash" : "user-trash-full", command: "dolphin --new-window trash:/", bin: true },
        { name: i18n("This PC"), icon: "computer", command: "nozaos-this-pc", bin: false },
        { name: i18n("NozaOS Tips"), icon: "nozaos-tips", command: "plasma-welcome", bin: false }
    ]

    readonly property var powerChoices: {
        const choices = [];
        if (session.canSuspend) {
            choices.push({ text: i18n("Sleep"), icon: "system-suspend", run: () => menu.leave(() => session.suspend()) });
        }
        if (session.canHibernate) {
            choices.push({ text: i18n("Hibernate"), icon: "system-suspend-hibernate", run: () => menu.leave(() => session.hibernate()) });
        }
        // "Skip" leaves out the question whether to; an app with unsaved
        // work still asks.
        if (session.canReboot) {
            choices.push({
                text: updateWaits ? i18n("Update and restart") : i18n("Restart"),
                icon: "system-reboot",
                run: () => menu.leave(() => session.requestReboot(Sessions.SessionManagement.ConfirmationMode.Skip))
            });
        }
        if (session.canShutdown) {
            choices.push({
                text: updateWaits ? i18n("Update and shut down") : i18n("Shut down"),
                icon: "system-shutdown",
                run: () => menu.leave(() => session.requestShutdown(Sessions.SessionManagement.ConfirmationMode.Skip))
            });
        }
        return choices;
    }

    readonly property var accountChoices: {
        const choices = [{ text: i18n("Change account settings"), icon: "user-properties", run: () => menu.start("systemsettings kcm_nozaos_accounts") }];
        if (session.canLock) {
            choices.push({ text: i18n("Lock"), icon: "system-lock-screen", run: () => menu.leave(() => session.lock()) });
        }
        if (session.canLogout) {
            choices.push({
                text: i18n("Sign out"),
                icon: "system-log-out",
                run: () => menu.leave(() => session.requestLogout(Sessions.SessionManagement.ConfirmationMode.Skip))
            });
        }
        if (session.canSwitchUser) {
            choices.push({ text: i18n("Switch user"), icon: "system-switch-user", run: () => menu.leave(() => session.switchUser()) });
        }
        return choices;
    }

    // Closes the menu first, so that it is not in the picture when the PC
    // wakes up or the screen is unlocked.
    function leave(action: var) {
        close();
        action();
    }

    Sessions.SessionManagement {
        id: session
    }

    Places {
        id: places
    }

    P5Support.DataSource {
        id: commands
        engine: "executable"
        onNewData: (source, data) => {
            disconnectSource(source);
            if (source === menu.updateCommand) {
                menu.updateWaits = data.stdout.trim() === "waits";
            } else if (source === menu.timesCommand) {
                try {
                    menu.openedAt = JSON.parse(data.stdout);
                } catch (error) {
                    menu.openedAt = {};
                }
            } else if (source === menu.recycleBinCommand) {
                menu.recycleBinEmpty = data.stdout.trim() === "true";
            }
        }
    }

    Connections {
        target: menu.launcher
        function onExpandedChanged() {
            if (menu.launcher.expanded) {
                menu.reset();
            }
        }
    }

    Binding {
        target: menu.launcher.runnerModel
        property: "query"
        value: menu.typed
    }

    KCoreAddons.KUser {
        id: user
    }

    // Both menus are windows of their own. Without the lines about their
    // status, the start menu would close the moment one takes the focus.
    Menus.AppActions {
        id: appMenu
        apps: menu.launcher.allAppsModel
        onStatusChanged: menu.launcher.hideOnWindowDeactivate = status !== PlasmaExtras.Menu.Open
        onStoreOpened: menu.close()
    }

    PlasmaExtras.Menu {
        id: fileMenu

        // The line of Recent the menu was opened on.
        property int row: -1

        function openFor(item: Item, index: int) {
            row = index;
            visualParent = item;
            openRelative();
        }

        placement: PlasmaExtras.Menu.RightPosedTopAlignedPopup
        onStatusChanged: menu.launcher.hideOnWindowDeactivate = status !== PlasmaExtras.Menu.Open

        PlasmaExtras.MenuItem {
            text: i18n("Open file location")
            icon: "document-open-folder"
            onClicked: {
                menu.launcher.recentModel.trigger(fileMenu.row, "openParentFolder", null);
                menu.close();
            }
        }

        PlasmaExtras.MenuItem {
            text: i18n("Remove from this list")
            icon: "list-remove"
            onClicked: menu.launcher.recentModel.trigger(fileMenu.row, "forget", null)
        }
    }

    PlasmaExtras.Menu {
        id: recycleBinMenu

        function openFor(item: Item) {
            visualParent = item;
            openRelative();
        }

        placement: PlasmaExtras.Menu.TopPosedLeftAlignedPopup
        onStatusChanged: menu.launcher.hideOnWindowDeactivate = status !== PlasmaExtras.Menu.Open

        PlasmaExtras.MenuItem {
            text: i18n("Open")
            icon: "document-open-folder"
            onClicked: menu.start(menu.desktopPlaces[0].command)
        }

        PlasmaExtras.MenuItem {
            text: i18n("Empty Recycle Bin")
            icon: "trash-empty"
            enabled: !menu.recycleBinEmpty
            // It asks first.
            onClicked: menu.start("/usr/libexec/nozaos-empty-recycle-bin")
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // Search field.
        Rectangle {
            Layout.fillWidth: true
            Layout.margins: menu.pad
            Layout.bottomMargin: Kirigami.Units.largeSpacing
            implicitHeight: Kirigami.Units.gridUnit * 2.5
            radius: height / 2
            color: Qt.alpha(Kirigami.Theme.textColor, 0.06)
            border.width: 1
            border.color: searchField.activeFocus ? Kirigami.Theme.highlightColor : Qt.alpha(Kirigami.Theme.textColor, 0.12)

            Kirigami.Icon {
                id: searchIcon
                anchors.left: parent.left
                anchors.leftMargin: Kirigami.Units.gridUnit * 0.9
                anchors.verticalCenter: parent.verticalCenter
                width: Kirigami.Units.iconSizes.smallMedium
                height: width
                source: "search"
            }

            PlasmaComponents.TextField {
                id: searchField
                anchors.left: searchIcon.right
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.bottom: parent.bottom
                anchors.leftMargin: Kirigami.Units.smallSpacing
                anchors.rightMargin: Kirigami.Units.gridUnit * 0.75
                focus: true
                background: null
                clearButtonShown: true
                placeholderText: i18n("Search apps, files, and settings")
                Accessible.name: placeholderText

                onTextChanged: menu.openList = ""
                // A click in the field leaves the list of all apps.
                onActiveFocusChanged: {
                    if (activeFocus) {
                        menu.showAllApps = false;
                    }
                }

                Keys.onDownPressed: resultsList.incrementCurrentIndex()
                Keys.onUpPressed: resultsList.decrementCurrentIndex()
                Keys.onReturnPressed: openResult()
                Keys.onEnterPressed: openResult()
                Keys.onEscapePressed: {
                    if (text.length > 0) {
                        text = "";
                    } else {
                        menu.close();
                    }
                }

                function openResult() {
                    if (menu.searching && resultsList.count > 0) {
                        menu.run(resultsList.model, Math.max(0, resultsList.currentIndex));
                    }
                }
            }
        }

        // Home: pinned apps, most used apps, recent files.
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.leftMargin: menu.pad
            Layout.rightMargin: menu.pad
            visible: menu.view === "home"
            spacing: 0

            RowLayout {
                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.largeSpacing

                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 4
                    font.weight: Font.DemiBold
                    text: i18n("Pinned")
                }

                PlasmaComponents.ToolButton {
                    text: i18n("All apps ›")
                    onClicked: menu.openAllApps()
                }
            }

            GridView {
                id: pinnedGrid
                Layout.fillWidth: true
                Layout.topMargin: Kirigami.Units.smallSpacing
                Layout.preferredHeight: Math.min(menu.pinnedRows, Math.max(1, Math.ceil(count / menu.columns))) * cellHeight
                cellWidth: menu.tileWidth
                cellHeight: menu.tileHeight
                // More pinned apps than there is room for: the grid scrolls.
                interactive: contentHeight > height
                boundsBehavior: Flickable.StopAtBounds
                clip: true
                model: menu.launcher.pinnedModel

                PlasmaComponents.ScrollBar.vertical: PlasmaComponents.ScrollBar {}

                delegate: Menus.AppTile {
                    required property int index
                    required property var model

                    width: pinnedGrid.cellWidth
                    height: pinnedGrid.cellHeight
                    iconSize: menu.tileIcon
                    text: model.display ?? ""
                    icon: model.decoration
                    onActivated: menu.run(pinnedGrid.model, index)
                    onMenuRequested: appMenu.openFor(this, model.favoriteId ?? "", text, null)
                }
            }

            Kirigami.Heading {
                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.largeSpacing
                Layout.topMargin: Kirigami.Units.largeSpacing
                Layout.bottomMargin: Kirigami.Units.smallSpacing
                visible: menu.launcher.mostUsed.shown
                level: 4
                font.weight: Font.DemiBold
                text: i18n("Most used")
            }

            Row {
                Layout.fillWidth: true
                visible: menu.launcher.mostUsed.shown

                Repeater {
                    model: menu.launcher.mostUsed.entries

                    delegate: Menus.AppTile {
                        required property var modelData

                        width: menu.tileWidth
                        height: menu.tileHeight
                        iconSize: menu.tileIcon
                        text: modelData.name
                        icon: modelData.icon
                        onActivated: {
                            menu.launcher.mostUsed.open(modelData.id);
                            menu.close();
                        }
                        onMenuRequested: appMenu.openFor(this, modelData.id, text, menu.launcher.mostUsed)
                    }
                }
            }

            Kirigami.Separator {
                Layout.fillWidth: true
                Layout.topMargin: Kirigami.Units.largeSpacing
                Layout.bottomMargin: Kirigami.Units.smallSpacing
                opacity: 0.6
            }

            RowLayout {
                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.largeSpacing

                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 4
                    font.weight: Font.DemiBold
                    text: i18n("Recent")
                }

                PlasmaComponents.ToolButton {
                    visible: recentGrid.count > 0
                    text: i18n("More ›")
                    // The recent files, as a folder in Files.
                    onClicked: menu.start("dolphin recentlyused:/files")
                }
            }

            GridView {
                id: recentGrid

                // Only whole lines, as many as there is room for.
                readonly property int places: Math.max(1, Math.floor(height / cellHeight)) * menu.recentColumns

                Layout.fillWidth: true
                Layout.fillHeight: true
                cellWidth: Math.floor(width / menu.recentColumns)
                cellHeight: Kirigami.Units.iconSizes.medium + Kirigami.Units.largeSpacing * 2
                interactive: false
                clip: true
                model: menu.launcher.recentModel

                delegate: Menus.ListRow {
                    required property int index
                    required property var model

                    width: recentGrid.cellWidth
                    height: recentGrid.cellHeight
                    visible: index < recentGrid.places
                    large: true
                    text: model.display ?? ""
                    note: menu.recentNote(String(model.url ?? ""), model.description ?? "")
                    icon: model.decoration
                    onActivated: menu.run(recentGrid.model, index)
                    onMenuRequested: fileMenu.openFor(this, index)
                }

                PlasmaComponents.Label {
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: Kirigami.Units.largeSpacing
                    visible: recentGrid.count === 0
                    opacity: 0.65
                    wrapMode: Text.Wrap
                    text: i18n("Files you open will show up here.")
                }
            }

            // The Recycle Bin, This PC and NozaOS Tips.
            Rectangle {
                Layout.fillWidth: true
                Layout.topMargin: Kirigami.Units.largeSpacing
                implicitHeight: placesRow.implicitHeight + Kirigami.Units.smallSpacing * 2
                radius: Kirigami.Units.cornerRadius * 2
                color: Qt.alpha(Kirigami.Theme.textColor, 0.05)

                RowLayout {
                    id: placesRow
                    anchors.fill: parent
                    anchors.margins: Kirigami.Units.smallSpacing
                    spacing: Kirigami.Units.smallSpacing

                    Repeater {
                        model: menu.desktopPlaces

                        delegate: Menus.ListRow {
                            required property var modelData

                            Layout.fillWidth: true
                            // The same width for each, whatever its name.
                            Layout.preferredWidth: 1
                            large: true
                            text: modelData.name
                            icon: modelData.icon
                            onActivated: menu.start(modelData.command)
                            onMenuRequested: {
                                if (modelData.bin) {
                                    recycleBinMenu.openFor(this);
                                }
                            }
                        }
                    }
                }
            }
        }

        // All apps.
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.leftMargin: menu.pad
            Layout.rightMargin: menu.pad
            visible: menu.view === "apps"
            spacing: Kirigami.Units.smallSpacing

            RowLayout {
                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.largeSpacing

                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 4
                    font.weight: Font.DemiBold
                    text: i18n("All apps")
                }

                PlasmaComponents.ToolButton {
                    text: i18n("‹ Back")
                    onClicked: menu.leaveAllApps()
                }
            }

            PlasmaComponents.ScrollView {
                Layout.fillWidth: true
                Layout.fillHeight: true

                ListView {
                    id: appsList

                    // The letters typed so far, while they come quickly.
                    property string letters: ""

                    function nameAt(row: int): string {
                        return model.data(model.index(row, 0), Qt.DisplayRole) ?? "";
                    }

                    // Goes to the first app whose name starts with what was
                    // typed. The same letter again goes to the next one.
                    function jump(letter: string) {
                        const same = letters === letter;
                        letters = same ? letter : letters + letter;
                        forgetLetters.restart();
                        const first = same ? currentIndex + 1 : letters.length > 1 ? currentIndex : 0;
                        for (let step = 0; step < count; step++) {
                            const row = (first + step) % count;
                            if (Menus.Match.plain(nameAt(row)).startsWith(letters)) {
                                currentIndex = row;
                                positionViewAtIndex(row, same ? ListView.Contain : ListView.Beginning);
                                return;
                            }
                        }
                    }

                    clip: true
                    model: menu.launcher.allAppsModel
                    currentIndex: 0
                    highlightMoveDuration: 0
                    boundsBehavior: Flickable.StopAtBounds

                    Timer {
                        id: forgetLetters
                        interval: 1000
                        onTriggered: appsList.letters = ""
                    }

                    Keys.onReturnPressed: menu.run(model, currentIndex)
                    Keys.onEnterPressed: menu.run(model, currentIndex)
                    Keys.onEscapePressed: menu.leaveAllApps()
                    Keys.onPressed: event => {
                        const letter = Menus.Match.plain(event.text);
                        if (/^[a-z0-9]$/.test(letter) && !(event.modifiers & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier))) {
                            jump(letter);
                            event.accepted = true;
                        }
                    }

                    delegate: Column {
                        id: entry

                        required property int index
                        required property var model
                        readonly property string letter: Menus.Match.letter(model.display ?? "")
                        readonly property bool startsLetter: index === 0 || Menus.Match.letter(appsList.nameAt(index - 1)) !== letter

                        width: appsList.width

                        PlasmaComponents.Label {
                            visible: entry.startsLetter
                            width: parent.width
                            height: Kirigami.Units.gridUnit * 1.75
                            leftPadding: Kirigami.Units.largeSpacing
                            verticalAlignment: Text.AlignBottom
                            bottomPadding: Kirigami.Units.smallSpacing
                            text: entry.letter
                            textFormat: Text.PlainText
                            font.weight: Font.DemiBold
                            opacity: 0.75
                        }

                        Menus.ListRow {
                            width: parent.width
                            current: entry.ListView.isCurrentItem
                            text: entry.model.display ?? ""
                            icon: entry.model.decoration
                            hoverHighlight: false
                            onHovered: position => {
                                if (menu.pointerMoved(position)) {
                                    appsList.currentIndex = entry.index;
                                }
                            }
                            onActivated: menu.run(appsList.model, entry.index)
                            onMenuRequested: appMenu.openFor(this, entry.model.favoriteId ?? "", text, null)
                        }
                    }
                }
            }
        }

        // Search results.
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.leftMargin: menu.pad
            Layout.rightMargin: menu.pad
            visible: menu.view === "results"

            PlasmaComponents.ScrollView {
                anchors.fill: parent

                ListView {
                    id: resultsList
                    clip: true
                    // With merged results the search has one list, in row 0.
                    model: menu.launcher.runnerModel.count > 0 ? menu.launcher.runnerModel.modelForRow(0) : null
                    currentIndex: 0
                    highlightMoveDuration: 0
                    onCountChanged: currentIndex = 0

                    delegate: Menus.ListRow {
                        required property int index
                        required property var model

                        width: resultsList.width
                        current: ListView.isCurrentItem
                        large: true
                        text: model.display ?? ""
                        note: model.description ?? ""
                        icon: model.decoration
                        hoverHighlight: false
                        onHovered: position => {
                            if (menu.pointerMoved(position)) {
                                resultsList.currentIndex = index;
                            }
                        }
                        onActivated: menu.run(resultsList.model, index)
                        onMenuRequested: appMenu.openFor(this, model.favoriteId ?? "", text, null)
                    }
                }
            }

            PlasmaComponents.Label {
                anchors.centerIn: parent
                visible: resultsList.count === 0 && !menu.launcher.runnerModel.querying
                opacity: 0.65
                text: i18n("No results")
            }
        }

        // The user, the folders and the power button.
        Kirigami.Separator {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.largeSpacing
            opacity: 0.6
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: menu.pad
            Layout.rightMargin: menu.pad
            Layout.topMargin: Kirigami.Units.largeSpacing
            Layout.bottomMargin: Kirigami.Units.largeSpacing
            spacing: Kirigami.Units.largeSpacing

            // The account: its picture and name are one button.
            Item {
                id: accountButton

                Layout.fillWidth: true
                Layout.maximumWidth: accountRow.implicitWidth + Kirigami.Units.largeSpacing * 2
                Layout.preferredHeight: powerButton.implicitHeight
                Layout.leftMargin: -Kirigami.Units.smallSpacing
                activeFocusOnTab: true
                Accessible.role: Accessible.ButtonMenu
                Accessible.name: i18n("Account: %1", accountName.text)
                Accessible.onPressAction: menu.toggleList("account")
                Keys.onReturnPressed: menu.toggleList("account")
                Keys.onEnterPressed: menu.toggleList("account")
                Keys.onSpacePressed: menu.toggleList("account")

                Rectangle {
                    anchors.fill: parent
                    radius: Kirigami.Units.cornerRadius * 1.5
                    color: Kirigami.Theme.highlightColor
                    opacity: accountMouse.pressed ? 0.28 : accountMouse.containsMouse || accountButton.activeFocus || menu.openList === "account" ? 0.16 : 0
                }

                RowLayout {
                    id: accountRow
                    anchors.fill: parent
                    anchors.leftMargin: Kirigami.Units.smallSpacing
                    anchors.rightMargin: Kirigami.Units.largeSpacing
                    spacing: Kirigami.Units.largeSpacing

                    KirigamiComponents.Avatar {
                        Layout.preferredWidth: Kirigami.Units.iconSizes.medium
                        Layout.preferredHeight: Kirigami.Units.iconSizes.medium
                        source: user.faceIconUrl
                        name: user.fullName || user.loginName
                    }

                    PlasmaComponents.Label {
                        id: accountName
                        Layout.fillWidth: true
                        text: user.fullName || user.loginName
                        textFormat: Text.PlainText
                        elide: Text.ElideRight
                    }
                }

                MouseArea {
                    id: accountMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: menu.toggleList("account")
                }
            }

            Item {
                Layout.fillWidth: true
            }

            Repeater {
                model: menu.launcher.choices.folders

                delegate: PlasmaComponents.ToolButton {
                    required property string modelData

                    icon.name: places.all[modelData].icon
                    Accessible.name: places.all[modelData].name
                    PlasmaComponents.ToolTip.text: places.all[modelData].name
                    PlasmaComponents.ToolTip.visible: hovered
                    PlasmaComponents.ToolTip.delay: Kirigami.Units.toolTipDelay
                    onClicked: menu.openPlace(modelData)
                }
            }

            PlasmaComponents.ToolButton {
                id: powerButton
                icon.name: "system-shutdown"
                checked: menu.openList === "power"
                Accessible.name: i18n("Power")
                PlasmaComponents.ToolTip.text: i18n("Power")
                PlasmaComponents.ToolTip.visible: hovered && menu.openList === ""
                PlasmaComponents.ToolTip.delay: Kirigami.Units.toolTipDelay
                onClicked: menu.toggleList("power")
            }
        }
    }

    // A click beside the small list that is open closes it.
    MouseArea {
        anchors.fill: parent
        visible: menu.openList !== ""
        onClicked: menu.closeList()
    }

    ChoiceList {
        visible: menu.openList === "power"
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.rightMargin: menu.pad
        anchors.bottomMargin: Kirigami.Units.gridUnit * 3.25
        choices: menu.powerChoices
        onFinished: menu.closeList()
    }

    ChoiceList {
        visible: menu.openList === "account"
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.leftMargin: menu.pad
        anchors.bottomMargin: Kirigami.Units.gridUnit * 3.25
        choices: menu.accountChoices
        onFinished: menu.closeList()
    }

    Component.onCompleted: searchField.forceActiveFocus()
}
