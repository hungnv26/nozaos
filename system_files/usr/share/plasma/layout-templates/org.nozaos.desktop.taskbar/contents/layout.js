// The NozaOS taskbar: a floating bar along the bottom edge. The start button,
// search and apps sit in the centre; the system tray and clock on the right.

var panel = new Panel
panel.location = "bottom"
panel.height = 48
panel.floating = true
panel.lengthMode = "fill"

// Two flexible spacers centre whatever sits between them.
panel.addWidget("org.kde.plasma.panelspacer")

var start = panel.addWidget("org.kde.plasma.kickoff")
start.currentConfigGroup = ["General"]
start.writeConfig("icon", "nozaos-start-here")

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
