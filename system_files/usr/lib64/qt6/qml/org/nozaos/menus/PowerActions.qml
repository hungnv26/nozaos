/*
    What can be done with this PC and this account: sleep, restart, shut
    down, lock, sign out. The start menu and the logo menu of the Minimal
    look both take their lines from here.

    Each line is { text, icon, run }. Only what this PC can do is listed.
*/
import QtQuick
import org.kde.plasma.private.sessions as Sessions

QtObject {
    id: actions

    // A new version of NozaOS is downloaded and starts with the next restart.
    property bool updateWaits: false

    readonly property Sessions.SessionManagement session: Sessions.SessionManagement {}

    // "Skip" leaves out the question whether to; an app with unsaved work
    // still asks.
    readonly property var power: {
        const lines = [];
        if (session.canSuspend) {
            lines.push({ text: i18nd("nozaos-menus", "Sleep"), icon: "system-suspend", run: () => session.suspend() });
        }
        if (session.canHibernate) {
            lines.push({ text: i18nd("nozaos-menus", "Hibernate"), icon: "system-suspend-hibernate", run: () => session.hibernate() });
        }
        if (session.canReboot) {
            lines.push({
                text: updateWaits ? i18nd("nozaos-menus", "Update and restart") : i18nd("nozaos-menus", "Restart"),
                icon: "system-reboot",
                run: () => session.requestReboot(Sessions.SessionManagement.ConfirmationMode.Skip)
            });
        }
        if (session.canShutdown) {
            lines.push({
                text: updateWaits ? i18nd("nozaos-menus", "Update and shut down") : i18nd("nozaos-menus", "Shut down"),
                icon: "system-shutdown",
                run: () => session.requestShutdown(Sessions.SessionManagement.ConfirmationMode.Skip)
            });
        }
        return lines;
    }

    readonly property var account: {
        const lines = [];
        if (session.canLock) {
            lines.push({ text: i18nd("nozaos-menus", "Lock"), icon: "system-lock-screen", run: () => session.lock() });
        }
        if (session.canLogout) {
            lines.push({
                text: i18nd("nozaos-menus", "Sign out"),
                icon: "system-log-out",
                run: () => session.requestLogout(Sessions.SessionManagement.ConfirmationMode.Skip)
            });
        }
        if (session.canSwitchUser) {
            lines.push({ text: i18nd("nozaos-menus", "Switch user"), icon: "system-switch-user", run: () => session.switchUser() });
        }
        return lines;
    }
}
