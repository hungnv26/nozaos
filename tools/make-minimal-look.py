#!/usr/bin/env python3
"""Writes the colours of the NozaOS Minimal look and its two theme packages.

Run from the top of the repo after changing a colour below:

    python3 tools/make-minimal-look.py

It writes the colour schemes NozaOSMinimalLight and NozaOSMinimalDark, each
once more for every other accent colour (NozaOSMinimalLightPine), the packages org.nozaos.minimal.light.desktop and org.nozaos.minimal.dark.desktop
(which tie the colours, window frames, panels, icons and app style together),
and the list of accent colours that /usr/bin/nozaos-look and its Settings page
read. The other parts have generators of their own: make-window-decoration.py,
make-plasma-style.py, make-minimal-icons.py, draw-minimal-wallpaper.py.
"""
import json
import os

SCHEMES = "system_files/usr/share/color-schemes"
LOOKS = "system_files/usr/share/plasma/look-and-feel"
ACCENTS_FILE = "system_files/usr/share/nozaos/accents.json"

# name: (label, on light, on dark). The first is what the colour schemes hold.
ACCENTS = {
    "blue": ("Blue", "#2b5c97", "#93bdee"),
    "graphite": ("Graphite", "#444c57", "#cdd3db"),
    "pine": ("Pine", "#2c6a56", "#86c9b1"),
    "copper": ("Copper", "#96522a", "#e6ac84"),
}

MODES = {
    "Light": {
        "accent": ACCENTS["blue"][1], "on_accent": "#ffffff", "tint": "#d5e0ee",
        "text": "#1e242c", "muted": "#5b6470", "link": "#24538c", "visited": "#6b4f9e",
        "good": "#2c7a4b", "warn": "#96522a", "bad": "#b3363f",
        "window": ("#f6f8fa", "#eceff3"), "view": ("#ffffff", "#f7f9fb"), "button": ("#ffffff", "#d5e0ee"),
        "header": ("#f6f8fa", "#fafbfc"), "tooltip": ("#fafbfc", "#eceff3"), "title_quiet": "#7a838f",
        "dark_part": ("#1d2026", "#16181d", "#eef0f3", "#a9b0ba", "#93bdee"),
    },
    "Dark": {
        "accent": ACCENTS["blue"][2], "on_accent": "#12161c", "tint": "#34465c",
        "text": "#eef0f3", "muted": "#a9b0ba", "link": "#93bdee", "visited": "#c0adea",
        "good": "#7cc79a", "warn": "#e6ac84", "bad": "#ec8e95",
        "window": ("#1d2026", "#262a32"), "view": ("#17191e", "#1d2026"), "button": ("#2a2f38", "#34465c"),
        "header": ("#1d2026", "#1a1d22"), "tooltip": ("#262a32", "#1d2026"), "title_quiet": "#8f97a3",
        "dark_part": ("#1d2026", "#16181d", "#eef0f3", "#a9b0ba", "#93bdee"),
    },
}


# KDE can tint a colour scheme with any accent by itself, but it mixes the
# accent with the background: chosen lines come out pale, with text on them
# that is hard to read. So each accent has a scheme of its own.
def with_accent(mode, c, accent):
    colour = ACCENTS[accent][1 if mode == "Light" else 2]
    if accent == "blue":
        return c
    share = 0.2 if mode == "Light" else 0.26
    return {**c, "accent": colour, "link": colour, "tint": mix(colour, c["window"][0], share),
            "button": (c["button"][0], mix(colour, c["button"][0], share)),
            "dark_part": (*c["dark_part"][:4], ACCENTS[accent][2])}


def mix(one, other, share):
    parts = [round(int(one[i:i + 2], 16) * share + int(other[i:i + 2], 16) * (1 - share)) for i in (1, 3, 5)]
    return "#" + "".join(f"{part:02x}" for part in parts)


def brightness(colour):
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    parts = [p / 12.92 if p <= 0.03928 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def contrast(one, other):
    light, dark = sorted((brightness(one), brightness(other)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def check(name, c):
    """Stops when text would be hard to read (WCAG AA: 4.5 to 1)."""
    for text, back in [("text", b) for b in ("window", "view", "button", "header", "tooltip", "tint")] + \
            [("muted", "window"), ("muted", "view"), ("link", "view"), ("link", "window"), ("bad", "window"),
             ("good", "window"), ("warn", "window"), ("on_accent", "accent")]:
        colour = c[back][0] if isinstance(c[back], tuple) else c[back]
        if contrast(c[text], colour) < 4.5:
            raise SystemExit(f"{name}: {text} on {back} has a contrast of only {contrast(c[text], colour):.2f}")


def rgb(text):
    return ",".join(str(int(text[i:i + 2], 16)) for i in (1, 3, 5))


def section(name, back, text, muted, c, accent=None):
    accent = accent or c["accent"]
    values = {
        "BackgroundAlternate": back[1], "BackgroundNormal": back[0],
        "DecorationFocus": accent, "DecorationHover": accent,
        "ForegroundActive": accent, "ForegroundInactive": muted, "ForegroundLink": c["link"],
        "ForegroundNegative": c["bad"], "ForegroundNeutral": c["warn"], "ForegroundNormal": text,
        "ForegroundPositive": c["good"], "ForegroundVisited": c["visited"],
    }
    return [f"[{name}]"] + [f"{key}={rgb(value)}" for key, value in values.items()] + [""]


def scheme(mode, accent, c):
    ending = "" if accent == "blue" else accent.capitalize()
    label = "" if accent == "blue" else f" – {ACCENTS[accent][0]}"
    out = f"""# NozaOS Minimal colour scheme. Generated by tools/make-minimal-look.py; do
# not edit by hand. The sections and effects follow the Breeze colour schemes
# by the KDE Visual Design Group.
# SPDX-License-Identifier: LGPL-2.0-or-later

[ColorEffects:Disabled]
Color=56,56,56
ColorAmount=0
ColorEffect=0
ContrastAmount=0.65
ContrastEffect=1
IntensityAmount=0.1
IntensityEffect=2

[ColorEffects:Inactive]
ChangeSelectionColor=true
Color=112,111,110
ColorAmount=0.025
ColorEffect=2
ContrastAmount=0.1
ContrastEffect=2
Enable=false
IntensityAmount=0
IntensityEffect=0
""".split("\n")
    text, muted = c["text"], c["muted"]
    dark, dark2, dark_text, dark_muted, dark_accent = c["dark_part"]
    out += section("Colors:Button", c["button"], text, muted, c)
    out += section("Colors:Complementary", (dark, dark2), dark_text, dark_muted, {**c, "link": dark_accent}, dark_accent)
    out += section("Colors:Header", c["header"], text, muted, c)
    out += section("Colors:Header][Inactive", c["header"][::-1], text, muted, c)
    chosen = section("Colors:Selection", (c["accent"], c["tint"]), c["on_accent"], c["on_accent"], c)
    on = rgb(c["on_accent"])
    out += [f"{line.split('=')[0]}={on}" if line.startswith("Foreground") else line for line in chosen]
    out += section("Colors:Tooltip", c["tooltip"], text, muted, c)
    out += section("Colors:View", c["view"], text, muted, c)
    out += section("Colors:Window", c["window"], text, muted, c)
    out += ["[General]", f"ColorScheme=NozaOSMinimal{mode}{ending}", f"Name=NozaOS Minimal {mode}{label}", "shadeSortColumn=true", "",
            "[KDE]", "contrast=4", "",
            "[WM]", f"activeBackground={rgb(c['header'][0])}", f"activeBlend={rgb(c['header'][0])}",
            f"activeForeground={rgb(text)}", f"inactiveBackground={rgb(c['header'][1])}",
            f"inactiveBlend={rgb(c['header'][1])}", f"inactiveForeground={rgb(c['title_quiet'])}", ""]
    return "\n".join(out)


def defaults(mode):
    dark = "-dark" if mode == "Dark" else ""
    return f"""[kdeglobals][KDE]
widgetStyle=NozaOSSquare

[kdeglobals][General]
ColorScheme=NozaOSMinimal{mode}

[kdeglobals][Icons]
Theme=NozaOS-minimal{dark}

[plasmarc][Theme]
name=NozaOS-minimal

[Wallpaper]
Image=NozaOS-minimal

[kcminputrc][Mouse]
cursorTheme=breeze_cursors

[kwinrc][org.kde.kdecoration2]
library=org.kde.kwin.aurorae
theme=__aurorae__svg__NozaOS-minimal{dark}
ButtonsOnLeft=XIA
ButtonsOnRight=

[kwinrc][WindowSwitcher]
LayoutName=thumbnail_grid

[ksplashrc][KSplash]
Theme=org.nozaos.light.desktop
"""


LAYOUT = """// The desktop of the NozaOS Minimal look: a bar at the top, a dock below, and a
// picture as the desktop background.
loadTemplate("org.nozaos.desktop.minimal")

var desktopsArray = desktopsForActivity(currentActivity());
for (var j = 0; j < desktopsArray.length; j++) {
    desktopsArray[j].wallpaperPlugin = "org.kde.image";
}
"""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


for mode, c in MODES.items():
    for accent in ACCENTS:
        colours = with_accent(mode, c, accent)
        check(f"{mode}, {accent}", colours)
        ending = "" if accent == "blue" else accent.capitalize()
        write(f"{SCHEMES}/NozaOSMinimal{mode}{ending}.colors", scheme(mode, accent, colours))
    name = f"org.nozaos.minimal.{mode.lower()}.desktop"
    write(f"{LOOKS}/{name}/contents/defaults", defaults(mode))
    write(f"{LOOKS}/{name}/contents/layouts/org.kde.plasma.desktop-layout.js", LAYOUT)
    write(f"{LOOKS}/{name}/metadata.json", json.dumps({
        "KPackageStructure": "Plasma/LookAndFeel",
        "KPlugin": {
            "Authors": [{"Name": "NozaOS"}], "Category": "",
            "Description": f"The NozaOS Minimal look with {mode.lower()} windows and bars",
            "Id": name, "License": "Apache-2.0", "Name": f"NozaOS Minimal {mode}",
            "Website": "https://github.com/hungnv26/nozaos",
        }}, indent=4) + "\n")

write(ACCENTS_FILE, json.dumps({name: {"label": label, "light": light, "dark": dark}
                                for name, (label, light, dark) in ACCENTS.items()}, indent=4) + "\n")
