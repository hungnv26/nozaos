/*
    The first page NozaOS adds to the Tips app: setting up the assistant in
    one step. Pick the AI service you have an account with, paste its key,
    and the assistant on the taskbar answers. Or skip it: the next page is
    one click away, and Settings > AI does the same later.

    The page only talks to the AI core (docs/ai-interface.md), the way
    Settings > AI does: the key goes into the PC's password store, and
    nothing is sent anywhere until "Save and try" is pressed.

    The text is looked up in nozaos-tips, as on the other pages.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.welcome as Welcome
import org.kde.plasma.workspace.dbus as DBus

Welcome.ScrollablePage {
    id: page

    heading: i18nd("nozaos-tips", "Meet your assistant")
    description: i18nd("nozaos-tips", "The box \"Ask NozaOS…\" on the taskbar takes questions in your own words: \"turn on dark mode\", \"why is my PC slow?\", \"where is my download?\". To answer, the assistant needs an AI service that you have an account with. You can skip this and set it up later in Settings > AI; the PC check-ups work without it.")

    // What GetSettings returned: the services to pick from, and whether
    // the assistant is set up already.
    property var settings: ({})
    readonly property var services: settings.services ?? []
    // "", "working", "ready" or "failed", and the sentence that goes with it.
    property string stage: ""
    property string message: ""
    // The models the service offers, once the key was taken.
    property var models: []

    function call(member, args, onReply) {
        DBus.SessionBus.asyncCall({
            "service": "org.nozaos.AI",
            "path": "/org/nozaos/AI",
            "iface": "org.nozaos.AI1",
            "member": member,
            "arguments": args.map(text => new DBus.string(text)),
            "signature": args.length > 0 ? "(" + "s".repeat(args.length) + ")" : ""
        }, reply => {
            let answer = null;
            try {
                answer = JSON.parse(String(reply.value?.value ?? ""));
            } catch (error) {
                answer = null;
            }
            onReply(answer);
        }, () => page.failed(i18nd("nozaos-tips", "The AI service is not running on this PC.")));
    }

    function failed(text) {
        stage = "failed";
        message = text;
    }

    // Saves the service and the key, then asks which models there are.
    function begin() {
        const service = services[serviceBox.currentIndex];
        if (!service || keyField.text.trim() === "")
            return;
        stage = "working";
        message = i18nd("nozaos-tips", "Asking the service…");
        call("SetSettings", [JSON.stringify({ "kind": "online", "url": service.url })], saved => {
            if (saved?.ok !== true) {
                failed(String(saved?.message ?? ""));
                return;
            }
            call("SetKey", [keyField.text.trim()], kept => {
                if (kept?.ok !== true) {
                    failed(String(kept?.message ?? ""));
                    return;
                }
                keyField.clear();
                call("Models", [], listed => {
                    if (listed?.ok !== true || (listed.models ?? []).length === 0) {
                        failed(String(listed?.message || i18nd("nozaos-tips", "The service listed no models.")));
                        return;
                    }
                    models = listed.models;
                    modelBox.currentIndex = Math.max(0, models.indexOf(listed.starter ?? ""));
                    finish();
                });
            });
        });
    }

    // Saves the model and tries one question.
    function finish() {
        stage = "working";
        message = i18nd("nozaos-tips", "Trying the model…");
        call("SetSettings", [JSON.stringify({ "model": models[modelBox.currentIndex] })], saved => {
            if (saved?.ok !== true) {
                failed(String(saved?.message ?? ""));
                return;
            }
            call("Test", [], tried => {
                if (tried?.ok !== true) {
                    failed(String(tried?.message ?? ""));
                    return;
                }
                stage = "ready";
                message = i18nd("nozaos-tips", "The assistant is ready. Try it: type a question into \"Ask NozaOS…\" on the taskbar.");
                call("GetSettings", [], answer => settings = answer ?? settings);
            });
        });
    }

    Component.onCompleted: call("GetSettings", [], answer => settings = answer ?? ({}))

    view: Flickable {
        id: flick

        contentWidth: width
        contentHeight: column.implicitHeight + 2 * Kirigami.Units.largeSpacing
        clip: true

        ColumnLayout {
            id: column

            x: Kirigami.Units.largeSpacing
            y: Kirigami.Units.largeSpacing
            width: flick.width - 2 * Kirigami.Units.largeSpacing
            spacing: Kirigami.Units.largeSpacing

            Kirigami.InlineMessage {
                Layout.fillWidth: true
                visible: page.settings.configured === true && page.stage === ""
                type: Kirigami.MessageType.Positive
                text: i18nd("nozaos-tips", "The assistant is set up on this PC. Settings > AI changes the service, the model and how much it may do.")
            }

            Kirigami.FormLayout {
                Layout.fillWidth: true

                QQC2.ComboBox {
                    id: serviceBox
                    Kirigami.FormData.label: i18nd("nozaos-tips", "AI service:")
                    model: page.services.map(service => service.name)
                    enabled: page.stage !== "working"
                }

                Kirigami.PasswordField {
                    id: keyField
                    Kirigami.FormData.label: i18nd("nozaos-tips", "Key:")
                    Layout.preferredWidth: Kirigami.Units.gridUnit * 22
                    placeholderText: i18nd("nozaos-tips", "Paste the key from your account with the service")
                    enabled: page.stage !== "working"
                    onAccepted: page.begin()
                }

                QQC2.ComboBox {
                    id: modelBox
                    Kirigami.FormData.label: i18nd("nozaos-tips", "Model:")
                    Layout.preferredWidth: Kirigami.Units.gridUnit * 22
                    visible: page.models.length > 0
                    model: page.models
                    enabled: page.stage !== "working"
                    onActivated: page.finish()
                }
            }

            RowLayout {
                spacing: Kirigami.Units.largeSpacing

                QQC2.Button {
                    text: i18nd("nozaos-tips", "Save and try")
                    icon.name: "dialog-ok-apply"
                    enabled: page.stage !== "working" && page.services.length > 0 && keyField.text.trim() !== ""
                    onClicked: page.begin()
                }

                QQC2.Button {
                    text: i18nd("nozaos-tips", "More choices in Settings > AI")
                    icon.name: "configure"
                    onClicked: Welcome.Utils.launchApp("kcm_nozaos_ai")
                }

                QQC2.BusyIndicator {
                    visible: page.stage === "working"
                    running: visible
                    implicitHeight: Kirigami.Units.iconSizes.medium
                    implicitWidth: implicitHeight
                }
            }

            Kirigami.InlineMessage {
                Layout.fillWidth: true
                visible: page.stage !== "" && page.message !== ""
                type: page.stage === "failed" ? Kirigami.MessageType.Error
                    : page.stage === "ready" ? Kirigami.MessageType.Positive : Kirigami.MessageType.Information
                text: page.message
            }

            QQC2.Label {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                opacity: 0.8
                text: i18nd("nozaos-tips", "The key is kept in this PC's password store. Your questions go to the service you picked, under its own terms, and that service charges you for what you use. NozaOS adds nothing to it and sees none of it.")
            }

            QQC2.Label {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                opacity: 0.8
                text: i18nd("nozaos-tips", "Not now? Go on to the next page. Nothing is sent anywhere until a service is set up.")
            }
        }
    }
}
