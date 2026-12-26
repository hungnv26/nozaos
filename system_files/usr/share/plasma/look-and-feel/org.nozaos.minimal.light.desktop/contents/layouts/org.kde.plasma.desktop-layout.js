// The desktop of the NozaOS Minimal look: a bar at the top, a dock below, and a
// picture as the desktop background.
loadTemplate("org.nozaos.desktop.minimal")

var desktopsArray = desktopsForActivity(currentActivity());
for (var j = 0; j < desktopsArray.length; j++) {
    desktopsArray[j].wallpaperPlugin = "org.kde.image";
}
