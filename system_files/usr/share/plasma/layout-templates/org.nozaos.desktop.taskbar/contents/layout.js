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

// NozaOS Assistant: its button opens the chat panel, and so does Win+C.
// Nothing is sent anywhere until a provider is set up in Settings > AI.
var assistant = panel.addWidget("org.nozaos.assistant")
assistant.currentConfigGroup = ["Shortcuts"]
assistant.writeConfig("global", "Meta+C")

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

// Win+A opens the tray's panel, as it opens quick settings on Windows.
// (Win+N for notifications is set by /usr/libexec/nozaos-user-updates: the
// notifications widget inside the tray does not exist yet at this point.)
var tray = panel.addWidget("org.kde.plasma.systemtray")
tray.currentConfigGroup = ["Shortcuts"]
tray.writeConfig("global", "Meta+A")
// The clock's text has a fixed size, Inter Regular at 8 points, instead of
// one the clock works out from the height of the taskbar, which came out
// larger than the rest of the taskbar's text.
var clock = panel.addWidget("org.kde.plasma.digitalclock")
clock.currentConfigGroup = ["Appearance"]
clock.writeConfig("autoFontAndSize", false)
clock.writeConfig("fontFamily", "Inter")
clock.writeConfig("fontSize", 8)
clock.writeConfig("fontStyleName", "Regular")
clock.writeConfig("fontWeight", 400)
