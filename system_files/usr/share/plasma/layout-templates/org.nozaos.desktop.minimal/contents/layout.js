// The two bars of the NozaOS Minimal look: a thin bar along the top edge, and
// a dock at the bottom that is as wide as what it holds.
//
// The keys are the same as with the NozaOS taskbar: the Windows key and Alt+F1
// open the search, Win+C the assistant, Win+A the tray's panel.

// ---- The bar at the top: the logo menu with the name of the app in use, the
// menus of that app, and at the right the tray, search and the clock.
var top = new Panel
top.location = "top"
top.height = 30
top.floating = false
top.lengthMode = "fill"

top.addWidget("org.nozaos.logomenu")
// The menus of the app in use. An app that does not hand its menus over keeps
// them in its window, and this shows nothing.
top.addWidget("org.kde.plasma.appmenu")
top.addWidget("org.kde.plasma.panelspacer")

var tray = top.addWidget("org.kde.plasma.systemtray")
tray.currentConfigGroup = ["Shortcuts"]
tray.writeConfig("global", "Meta+A")

var search = top.addWidget("org.nozaos.search")
search.currentConfigGroup = ["Shortcuts"]
search.writeConfig("global", "Alt+F1")

// Date and time on one line, in the size of the rest of the bar.
var clock = top.addWidget("org.kde.plasma.digitalclock")
clock.currentConfigGroup = ["Appearance"]
clock.writeConfig("autoFontAndSize", false)
clock.writeConfig("fontFamily", "Inter")
clock.writeConfig("fontSize", 7)
clock.writeConfig("fontStyleName", "Medium")
clock.writeConfig("fontWeight", 500)
clock.writeConfig("dateDisplayFormat", "BesideTime")
clock.writeConfig("dateFormat", "custom")
clock.writeConfig("customDateFormat", "ddd d MMM")

// ---- The dock: all apps, the assistant, the apps, the Recycle Bin.
var dock = new Panel
dock.location = "bottom"
dock.height = 56
dock.floating = true
dock.alignment = "center"
dock.lengthMode = "fit"
// It slides away while a window is over its place and comes back with the mouse
// at the bottom edge. A dock that always stays keeps its strip free over the
// whole width: empty to its left and right under every maximised window.
// Settings > Personalization > Taskbar changes it (/usr/bin/nozaos-taskbar).
dock.hiding = "dodgewindows"

dock.addWidget("org.nozaos.allapps")

var assistant = dock.addWidget("org.nozaos.assistant")
assistant.currentConfigGroup = ["Shortcuts"]
assistant.writeConfig("global", "Meta+C")

var tasks = dock.addWidget("org.kde.plasma.icontasks")
tasks.currentConfigGroup = ["General"]
tasks.writeConfig("fill", false)
// What the dock holds to begin with; pinning and unpinning works as ever.
tasks.writeConfig("launchers", [
    "preferred://filemanager",
    "preferred://browser",
    "applications:org.kde.gwenview.desktop",
    "applications:org.kde.kwrite.desktop",
    "applications:org.kde.discover.desktop",
    "applications:systemsettings.desktop"
])

dock.addWidget("org.nozaos.recyclebin")
