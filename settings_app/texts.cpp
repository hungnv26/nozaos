// The names and descriptions of system_files/usr/share/nozaos/settings/groups.json,
// written out once more. The program takes them from the data file when it
// runs; they are repeated here because this is where the translation tools
// look for text (tools/translations.py reads the i18n calls of source files,
// not data files). Nothing calls this function.
//
// Keep the two in step: a name changed in groups.json is changed here, then
// "tools/translations.py update nozaos-settings" brings the .po files along.
// tests/settings/test_groups.py fails when they differ.
#include <KLocalizedString>

#include <QStringList>

QStringList textsOfTheDataFile();

QStringList textsOfTheDataFile()
{
    return {
        // system
        i18n("System"),
        i18n("Display"),
        i18n("Resolution, scaling, arrangement of screens"),
        i18n("Night light"),
        i18n("Warmer colors in the evening"),
        i18n("Sound"),
        i18n("Output, input, app volume"),
        i18n("Notifications"),
        i18n("Alerts and do not disturb"),
        i18n("Power and battery"),
        i18n("Sleep, screen off, power mode"),
        i18n("Storage"),
        i18n("Health of the drives in this PC"),
        i18n("Backups"),
        i18n("Keep copies of your files on another drive"),
        i18n("Accessibility"),
        i18n("Help with seeing, hearing, and using the keyboard and mouse"),
        i18n("Startup and shutdown"),
        i18n("Reopen apps after signing in, ask before shutting down"),
        i18n("About"),
        i18n("Version of NozaOS, processor, memory"),
        // devices
        i18n("Bluetooth and devices"),
        i18n("Bluetooth"),
        i18n("Pair and manage devices"),
        i18n("Printers"),
        i18n("Add and manage printers"),
        i18n("Mouse"),
        i18n("Pointer speed, buttons, scrolling"),
        i18n("Touchpad"),
        i18n("Tapping, scrolling, gestures"),
        i18n("Keyboard"),
        i18n("Layouts, key repeat, special keys"),
        i18n("Keyboard shortcuts"),
        i18n("Keys that start apps and actions"),
        i18n("Touchscreen"),
        i18n("Turn touch on or off, choose its screen"),
        i18n("Drawing tablet"),
        i18n("Pen buttons, pressure, which screen it draws on"),
        i18n("Removable drives"),
        i18n("Make USB drives ready as soon as they are plugged in"),
        // network
        i18n("Network and internet"),
        i18n("Wi-Fi and network"),
        i18n("Connections, passwords, VPN"),
        i18n("Proxy"),
        i18n("A server that stands between this PC and the internet"),
        i18n("Remote Desktop"),
        i18n("Let another computer see and control this PC"),
        // personalization
        i18n("Personalization"),
        i18n("Wallpaper"),
        i18n("The picture behind your windows"),
        i18n("Theme"),
        i18n("Light or dark, and the whole look at once"),
        i18n("Look"),
        i18n("Standard or Minimal, light or dark, accent color"),
        i18n("Colors"),
        i18n("Accent color and color scheme"),
        i18n("Taskbar"),
        i18n("Show or hide the search button"),
        i18n("Fonts"),
        i18n("Typeface and size of text"),
        i18n("Mouse pointer"),
        i18n("Shape and size of the pointer"),
        i18n("Lock screen"),
        i18n("When the screen locks, and what it shows"),
        i18n("System sounds"),
        i18n("The sounds that come with notifications"),
        // apps
        i18n("Apps"),
        i18n("Default apps"),
        i18n("Browser, mail, music, video and more"),
        i18n("File types"),
        i18n("Which app opens which kind of file"),
        i18n("Startup apps"),
        i18n("Apps that start when you sign in"),
        i18n("App permissions"),
        i18n("What each app may use"),
        // accounts
        i18n("Accounts"),
        i18n("Your account"),
        i18n("How you sign in, and who else uses this PC"),
        i18n("Users"),
        i18n("Add, change or remove the people who use this PC"),
        i18n("Sign-in screen"),
        i18n("How it looks, and signing in without a password"),
        i18n("Online accounts"),
        i18n("Google, Nextcloud and other accounts"),
        i18n("Saved passwords"),
        i18n("Where apps keep the passwords you let them remember"),
        // time
        i18n("Time and language"),
        i18n("Date and time"),
        i18n("Clock, time zone"),
        i18n("Language"),
        i18n("The language of the desktop, and its dates and numbers"),
        i18n("Region formats"),
        i18n("Each format by itself: numbers, dates, currency, paper"),
        i18n("Typing"),
        i18n("Type Vietnamese, Chinese, Japanese and more"),
        i18n("Spelling"),
        i18n("The languages checked for spelling mistakes"),
        // gaming
        i18n("Gaming"),
        i18n("Gaming"),
        i18n("Games, the games store, and controllers"),
        i18n("Game controllers"),
        i18n("Try out the buttons and sticks"),
        // windows-apps
        i18n("Windows apps"),
        i18n("Windows apps"),
        i18n("Install and run Windows apps and games"),
        // security
        i18n("Privacy and security"),
        i18n("Security"),
        i18n("Firewall, updates, disk encryption, Secure Boot"),
        i18n("Recent files"),
        i18n("Which files are remembered as recently used"),
        i18n("Feedback"),
        i18n("What is sent to the makers of the desktop about how it is used"),
        // assistant
        i18n("AI assistant"),
        i18n("Assistant"),
        i18n("Where its answers come from, and what it may do"),
        // update
        i18n("Update"),
        i18n("NozaOS Update"),
        i18n("Installed version, updates, going back"),
        // more
        i18n("More settings"),
    };
}
