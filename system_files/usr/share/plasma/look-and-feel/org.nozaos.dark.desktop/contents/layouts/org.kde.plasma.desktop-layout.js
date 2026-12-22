// The desktop a new user starts with: the NozaOS taskbar, and a picture as
// the desktop background.
loadTemplate("org.nozaos.desktop.taskbar")

var desktopsArray = desktopsForActivity(currentActivity());
for (var j = 0; j < desktopsArray.length; j++) {
    desktopsArray[j].wallpaperPlugin = "org.kde.image";
}
