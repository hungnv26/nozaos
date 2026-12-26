/*
    Which look the desktop has: today's, with round corners, or NozaOS
    Minimal, where every corner is square.

    The Minimal panel style carries a mark for this in the picture its popups
    are drawn from (tools/make-plasma-style.py), so nothing else has to be
    told: NozaOS's own widgets ask corner() for each of their corners.
*/
pragma Singleton

import QtQuick
import org.kde.ksvg as KSvg

QtObject {
    id: look

    property bool square: false

    function corner(radius: real): real {
        return square ? 0 : radius;
    }

    function read() {
        square = picture.hasElement("nozaos-square");
    }

    readonly property KSvg.Svg picture: KSvg.Svg {
        imagePath: "dialogs/background"
        onRepaintNeeded: look.read()
    }

    Component.onCompleted: read()
}
