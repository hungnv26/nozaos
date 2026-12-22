// The NozaOS taskbar: a floating bar along the bottom edge. The start button,
// search and apps sit in the centre; the system tray and clock on the right.

var panel = new Panel
panel.location = "bottom"
panel.height = 48
panel.floating = true
panel.lengthMode = "fill"

// Two flexible spacers centre whatever sits between them.
panel.addWidget("org.kde.plasma.panelspacer")

// The NozaOS start menu; its button shows the NozaOS logo.
var start = panel.addWidget("org.nozaos.startmenu")
// Alt+F1 opens it, as it does Plasma's own menu; the Windows key does too.
start.currentConfigGroup = ["Shortcuts"]
start.writeConfig("global", "Alt+F1")

panel.addWidget("org.kde.milou")

var tasks = panel.addWidget("org.kde.plasma.icontasks")
tasks.currentConfigGroup = ["General"]
// Take only the room the icons need, so that the spacers can centre them.
tasks.writeConfig("fill", false)
tasks.writeConfig("launchers", [
    "preferred://filemanager",
    "preferred://browser",
    "applications:systemsettings.desktop",
    "applications:org.kde.plasma-systemmonitor.desktop"
])

panel.addWidget("org.kde.plasma.panelspacer")

panel.addWidget("org.kde.plasma.systemtray")
panel.addWidget("org.kde.plasma.digitalclock")
