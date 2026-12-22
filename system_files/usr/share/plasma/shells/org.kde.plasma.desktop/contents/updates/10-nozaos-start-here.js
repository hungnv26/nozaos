/*
   Sets the application launcher's button to the NozaOS logo. The panel is
   dark, so this uses the logo's version for dark backgrounds.

   Plasma runs each script in this folder once per user. This one follows
   the same pattern as the 00-start-here-2.js script from Fedora's
   kde-settings package.

   SPDX-License-Identifier: GPL-2.0-or-later
*/

var panels = panelIds;
for (var i = 0; i < panels.length; ++i) {
    var panel = panelById(panels[i]);
    if (!panel) continue;
    var widgets = panel.widgetIds;
    for (var j = 0; j < widgets.length; ++j) {
        var widget = panel.widgetById(widgets[j]);
        if (!widget) continue;
        if (widget.type != "org.kde.plasma.kickoff" &&
            widget.type != "org.kde.plasma.kicker" &&
            widget.type != "org.kde.plasma.kickerdash")
            continue;
        widget.currentConfigGroup = ["General"];
        widget.writeConfig("icon", "nozaos-start-here");
    }
}
