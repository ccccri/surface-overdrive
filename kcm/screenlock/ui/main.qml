// SPDX-License-Identifier: MIT
import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCMUtils
import "file:///usr/share/surface-overdrive/unlock" as Unlock

// "Screen Locking": the page of Plasma as it is, with "Unlock with: Password only / PIN / Pattern" added at the end of its form, in
// its columns. The PIN or pattern works on the lock screen and on the login screen; the password keeps working everywhere (see
// src/overdrive/unlock.py). Setting or removing one asks for the password of the user, through polkit.
// Then "Face unlock": the switch of src/overdrive/face.py (Gaze with the front and infrared cameras); faces and Gaze's own
// settings are on Gaze's page, opened from here.
Kirigami.Page {
    id: wrapper

    title: kcm.name
    padding: 0
    Kirigami.ColumnView.fillWidth: true
    actions: kcm.stockPage ? kcm.stockPage.actions : []        // "Configure Appearance..." of Plasma
    Bars { target: wrapper }

    property var unlock: ({ kind: "", blocked: false })   // overdrivectl unlock
    property bool working: false
    property string message: ""
    property bool messageIsError: false

    property var face: ({ installed: false, enabled: false, daemon: false, bridge: false, led: "" })   // overdrivectl face
    property bool faceWorking: false

    function reload() { kcm.call("state", ["unlock"]); kcm.call("faceState", ["face"]) }
    function setFace(on) {
        message = ""
        faceWorking = true
        kcm.call("faceSet", ["face", on ? "on" : "off"])
    }
    function setCode(kind, code) {
        message = ""
        working = true
        kcm.callWithInput("set", ["unlock", "set", kind], code + "\n")
    }
    function clearCode() {
        message = ""
        working = true
        kcm.call("clear", ["unlock", "clear"])
    }
    Connections {
        target: kcm
        function onCallFinished(tag, ok, output, error) {
            if (tag === "faceState") {
                try { wrapper.face = JSON.parse(output) } catch (e) {}
                faceSwitch.checked = wrapper.face.enabled
                return
            }
            if (tag === "faceSet") {
                wrapper.faceWorking = false
                // pkexec exits with 126 when the password prompt is closed: nothing changed, nothing to say
                const cancelled = !ok && /126|dismissed|Not authorized/.test(error)
                if (!ok && !cancelled) {
                    wrapper.messageIsError = true
                    wrapper.message = "Face unlock could not be changed: " + (error.trim() || output.trim() || "unknown error")
                } else if (ok && faceSwitch.checked) {
                    wrapper.messageIsError = false
                    wrapper.message = "Face unlock is on. Add your face with Faces and Security… (faces added before a change of cameras or security level must be added again)."
                }
                kcm.call("faceState", ["face"])
                return
            }
            if (tag !== "state" && tag !== "set" && tag !== "clear") return
            let answer = null
            try { answer = JSON.parse(output) } catch (e) {}
            if (answer && answer.kind !== undefined) wrapper.unlock = answer
            if (tag === "state") return
            wrapper.working = false
            const result = answer ? answer.result : "failed"
            wrapper.messageIsError = result === "failed"
            wrapper.message = result === "done"
                ? (wrapper.unlock.kind === "pin" ? "The PIN is set. It unlocks the screen from the next lock."
                   : wrapper.unlock.kind === "pattern" ? "The pattern is set. It unlocks the screen from the next lock."
                   : "The screen unlocks with the password only.")
                : result === "cancelled" ? "" : "That did not work: " + ((answer && answer.error) || error || "unknown error")
            radios.sync()
        }
    }
    Component.onCompleted: { kcm.loadStock("kcm_screenlocker"); reload() }
    // the form of Plasma outlives this page when System Settings goes to another one: it must not keep pointing at ours
    Component.onDestruction: { try { if (stockForm) stockForm.twinFormLayouts = [] } catch (e) {} }

    // The form of Plasma's page: ours sits right under it and is its twin, so that the labels of both share one column
    function form(item, depth) {
        if (!item || depth > 10) return null
        if (String(item).indexOf("FormLayout") >= 0) return item
        for (let i = 0; item.children && i < item.children.length; i++) {
            const found = form(item.children[i], depth + 1)
            if (found) return found
        }
        return null
    }
    property Item stockForm: null
    function twin() {
        const page = kcm.stockPage
        if (!page || stockForm) return
        try {
            const found = form(page.flickable ? page.flickable.contentItem : page, 0)
            if (!found) return
            found.twinFormLayouts = [ours]
            ours.twinFormLayouts = [found]
            stockForm = found
        } catch (e) {
            console.warn("Surface Control: could not line up with the Screen Locking page of Plasma:", e)
        }
    }
    Timer { interval: 300; repeat: true; running: kcm.stockPage !== null && wrapper.stockForm === null && tries < 10; property int tries: 0; onTriggered: { tries++; wrapper.twin() } }

    // The whole page scrolls as one (Plasma's form, then ours) when the window is short, upright or with the keyboard open
    QQC2.ScrollView {
        id: scroller
        anchors.fill: parent
        contentWidth: availableWidth
        QQC2.ScrollBar.horizontal.policy: QQC2.ScrollBar.AlwaysOff

    ColumnLayout {
        width: scroller.availableWidth
        spacing: 0

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.smallSpacing
            visible: wrapper.message.length > 0
            type: wrapper.messageIsError ? Kirigami.MessageType.Error : Kirigami.MessageType.Positive
            text: wrapper.message
            showCloseButton: true
            onVisibleChanged: if (!visible) wrapper.message = ""
        }
        Item {
            id: holder
            Layout.fillWidth: true
            // as high as the content of the Plasma page, so that ours follows right under its last row
            Layout.preferredHeight: page && page.flickable ? page.flickable.contentHeight + Kirigami.Units.largeSpacing : Kirigami.Units.gridUnit * 12
            readonly property Item page: kcm.stockPage
            onPageChanged: if (page) { page.parent = holder; page.anchors.fill = holder; page.visible = true; wrapper.twin() }
            Kirigami.PlaceholderMessage {
                anchors.centerIn: parent
                width: parent.width - Kirigami.Units.gridUnit * 4
                visible: kcm.stockError.length > 0
                icon.name: "dialog-warning"
                text: i18n("This page could not be loaded")
                explanation: kcm.stockError
            }
        }
        Kirigami.FormLayout {
            id: ours
            Layout.fillWidth: true
            Layout.leftMargin: Kirigami.Units.largeSpacing
            Layout.rightMargin: Kirigami.Units.largeSpacing

            Kirigami.Separator {
                Kirigami.FormData.isSection: true
            }
            QQC2.RadioButton {
                id: passwordChoice
                Kirigami.FormData.label: "Unlock with:"
                text: "Password only"
                QQC2.ButtonGroup.group: unlockGroup
                enabled: !wrapper.working
                checked: wrapper.unlock.kind === ""
                onClicked: if (wrapper.unlock.kind !== "") wrapper.clearCode(); else radios.sync()
            }
            QQC2.RadioButton {
                id: pinChoice
                text: "PIN"
                QQC2.ButtonGroup.group: unlockGroup
                enabled: !wrapper.working
                checked: wrapper.unlock.kind === "pin"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                QQC2.ToolTip.text: "4 to 12 digits on a keypad, on the lock screen and on the login screen"
                onClicked: if (wrapper.unlock.kind !== "pin") setup.start("pin"); else radios.sync()
            }
            QQC2.RadioButton {
                id: patternChoice
                text: "Pattern"
                QQC2.ButtonGroup.group: unlockGroup
                enabled: !wrapper.working
                checked: wrapper.unlock.kind === "pattern"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                QQC2.ToolTip.text: "A line through at least 4 of nine dots, on the lock screen and on the login screen"
                onClicked: if (wrapper.unlock.kind !== "pattern") setup.start("pattern"); else radios.sync()
            }
            QQC2.Button {
                id: changeButton
                visible: wrapper.unlock.kind !== ""
                enabled: !wrapper.working
                text: wrapper.unlock.kind === "pin" ? "Change PIN…" : "Change Pattern…"
                icon.name: "document-edit"
                onClicked: setup.start(wrapper.unlock.kind)
            }
            QQC2.Label {
                id: note
                visible: wrapper.unlock.kind !== ""
                Layout.maximumWidth: Kirigami.Units.gridUnit * 22
                wrapMode: Text.WordWrap
                font: Kirigami.Theme.smallFont
                opacity: 0.8
                text: wrapper.unlock.blocked
                      ? "Off after too many wrong tries: unlock once with the password to turn it back on."
                      : "The password still works everywhere. After five wrong tries only the password unlocks, until it is used once. "
                        + "After logging in with the " + (wrapper.unlock.kind === "pin" ? "PIN" : "pattern")
                        + ", KDE Wallet asks for the password the first time an app needs it."
            }

            Kirigami.Separator {
                Kirigami.FormData.isSection: true
                visible: wrapper.face.installed
            }
            QQC2.Switch {
                id: faceSwitch
                visible: wrapper.face.installed
                Kirigami.FormData.label: "Face unlock:"
                text: "Front and infrared cameras"
                enabled: !wrapper.faceWorking
                checked: wrapper.face.enabled
                onToggled: wrapper.setFace(checked)
            }
            QQC2.BusyIndicator {
                visible: wrapper.faceWorking
                running: visible
                Layout.preferredHeight: Kirigami.Units.iconSizes.medium
            }
            QQC2.Label {
                visible: wrapper.face.installed
                Layout.maximumWidth: Kirigami.Units.gridUnit * 22
                wrapMode: Text.WordWrap
                font: Kirigami.Theme.smallFont
                opacity: 0.8
                text: wrapper.faceWorking ? "Changing… the first time Gaze downloads its models, which takes a few minutes."
                      : !wrapper.face.enabled ? "Look at the tablet to unlock the screen, and on the login screen press Enter with the password field empty. The password, PIN and pattern keep working."
                      : !wrapper.face.daemon ? "On, but Gaze is not running: turn it off and on again, or restart the tablet."
                      : "Both cameras must recognize you, with open eyes looking at the tablet: in the dark, use the PIN, pattern or password. "
                        + "The infrared light flashes while the camera looks."
                        + (wrapper.face.led === "dark" ? " Last time the infrared light lit nothing: tell the Surface Overdrive project."
                           : wrapper.face.led === "failed" ? " Last time the infrared light could not be switched on." : "")
            }
            QQC2.Button {
                visible: wrapper.face.installed
                enabled: wrapper.face.enabled && !wrapper.faceWorking
                text: "Faces and Security…"
                icon.name: "preferences-desktop-user"
                onClicked: KCMUtils.KCMLauncher.openSystemSettings("kcm_gaze")
            }
        }
        Item { Layout.preferredHeight: Kirigami.Units.largeSpacing }
    }
    }

    // ---- our rows, in the form "ours" 
    Item {
        id: radios
        visible: false
        // the buttons follow the state; a click that is cancelled (dialog closed, password not given) puts them back
        function sync() {
            passwordChoice.checked = wrapper.unlock.kind === ""
            pinChoice.checked = wrapper.unlock.kind === "pin"
            patternChoice.checked = wrapper.unlock.kind === "pattern"
        }
        Connections { target: wrapper; function onUnlockChanged() { radios.sync() } }
    }
    QQC2.ButtonGroup { id: unlockGroup }

    // ---- choosing a new PIN or pattern: twice, the second time to be sure of it. A plain modal dialog: nothing in it scrolls, so a
    // finger drawing the pattern or sliding over the keys moves nothing but the line.
    QQC2.Dialog {
        id: setup
        property string kind: "pin"
        property string first: ""
        property string code: ""
        property string problem: ""
        readonly property bool again: first.length > 0
        // keys as big as the window allows, between the size of the lock screen's smallest and a thumb's
        readonly property real key: Math.max(Kirigami.Units.gridUnit * 2.4, Math.min(Kirigami.Units.gridUnit * 3.6,
                                    (parent ? parent.height : 600) / 9, (parent ? parent.width : 600) / 5))

        function start(newKind) {
            wrapper.message = ""
            kind = newKind
            first = ""
            code = ""
            problem = ""
            open()
        }
        function done(entered) {
            if (!again) {
                first = entered
                code = ""
                problem = ""
                return
            }
            if (entered !== first) {
                first = ""
                code = ""
                problem = kind === "pin" ? "The two PINs were different. Start again." : "The two patterns were different. Start again."
                return
            }
            const chosen = entered
            first = ""
            code = ""
            close()
            wrapper.setCode(kind, chosen)
        }
        onClosed: { first = ""; code = ""; if (!wrapper.working) radios.sync() }

        parent: QQC2.Overlay.overlay
        anchors.centerIn: parent
        modal: true
        focus: true
        closePolicy: QQC2.Popup.CloseOnEscape | QQC2.Popup.CloseOnPressOutside
        title: kind === "pin" ? "Choose a PIN" : "Choose a Pattern"
        standardButtons: QQC2.Dialog.Cancel
        padding: Kirigami.Units.largeSpacing * 2

        contentItem: ColumnLayout {
            spacing: Kirigami.Units.largeSpacing
            focus: true
            Keys.onPressed: event => {
                if (setup.kind !== "pin") return
                if (event.key === Qt.Key_Backspace) { setupPin.erase(); event.accepted = true }
                else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) { if (setup.code.length >= 4) setup.done(setup.code); event.accepted = true }
                else if (event.text.length === 1 && event.text >= "0" && event.text <= "9") { setupPin.type(event.text); event.accepted = true }
            }
            QQC2.Label {
                Layout.fillWidth: true
                Layout.preferredWidth: Kirigami.Units.gridUnit * 16
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                text: setup.kind === "pin"
                      ? (setup.again ? "Type the same PIN again" : "Type a PIN of 4 to 12 digits")
                      : (setup.again ? "Draw the same pattern again" : "Draw a pattern through at least 4 dots")
            }
            QQC2.Label {
                Layout.fillWidth: true
                Layout.preferredWidth: Kirigami.Units.gridUnit * 16
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                // keeps its line while empty, so that the pad does not jump when a message comes and goes
                text: setup.problem.length > 0 ? setup.problem : " "
                color: Kirigami.Theme.negativeTextColor
            }
            Unlock.PinPad {
                id: setupPin
                Layout.alignment: Qt.AlignHCenter
                visible: setup.kind === "pin"
                key: setup.key
                code: setup.code
                // the second time the length is known: the PIN is taken at its last digit, as on the lock screen
                length: setup.again ? setup.first.length : 0
                onEdited: code => { setup.code = code; if (code.length > 0) setup.problem = "" }
                onSubmit: setup.done(setup.code)
            }
            Unlock.PatternPad {
                Layout.alignment: Qt.AlignHCenter
                visible: setup.kind === "pattern"
                key: setup.key
                onDrawn: dots => {
                    if (dots.length < 4) {
                        setup.problem = "Join at least 4 dots."
                        return
                    }
                    setup.problem = ""
                    setup.done(dots)
                }
            }
        }
    }
}
