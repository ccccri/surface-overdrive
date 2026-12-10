/*
 * Surface Overdrive: a switch in the system tray for the on-screen keyboard. Plasma 6.8's own item ("On-Screen Keyboard",
 * org.kde.plasma.manage-inputmethod) hides itself in the tray's overflow and a tap opens its settings page; the owner wanted
 * what Plasma had before: one tap to choose whether the keyboard opens by itself when a text field is tapped (the automatic
 * choice is not always right), shown in the tray (2026-12-10). Hold to show it now; right click for the other choices.
 * The keyboard's settings stay KWin's: this only sets its mode (Never / NonMouseInput) through the same API as Plasma's item.
 */
import QtQuick

import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.workspace.keyboardlayout as Keyboards
import org.kde.kcmutils // KCMLauncher
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root

    readonly property var osk: Keyboards.KWinVirtualKeyboard
    readonly property bool automatic: osk.mode !== Keyboards.KWinVirtualKeyboard.Never

    function toggle() {
        if (osk.visible)
            osk.active = false;
        osk.mode = automatic ? Keyboards.KWinVirtualKeyboard.Never : Keyboards.KWinVirtualKeyboard.NonMouseInput;
    }

    Plasmoid.status: osk.available ? PlasmaCore.Types.ActiveStatus : PlasmaCore.Types.PassiveStatus
    Plasmoid.icon: automatic ? "input-keyboard-virtual-show-symbolic" : "input-keyboard-virtual-off-symbolic"
    Plasmoid.title: i18n("On-Screen Keyboard")
    toolTipMainText: i18n("On-Screen Keyboard")
    toolTipSubText: automatic ? i18n("Opens by itself when you tap a text field\nTap: never open by itself. Hold: show it now")
                              : i18n("Does not open by itself\nTap: open when a text field is tapped. Hold: show it now")
    Plasmoid.onActivated: toggle()

    preferredRepresentation: fullRepresentation
    fullRepresentation: Kirigami.Icon {
        source: Plasmoid.icon
        active: mouse.containsMouse
        Accessible.name: Plasmoid.title
        Accessible.description: root.toolTipSubText
        Accessible.role: Accessible.Button

        // a short press to the opposite state: a quick visual answer to the tap
        scale: mouse.pressed ? 0.85 : 1
        Behavior on scale { NumberAnimation { duration: 120; easing.type: Easing.OutBack } }

        MouseArea {
            id: mouse
            anchors.fill: parent
            hoverEnabled: true
            acceptedButtons: Qt.LeftButton
            onClicked: root.toggle()
            // holding shows the keyboard at once (the menu was hard to reach with a finger, owner 2026-12-10); the other
            // choices stay in the right-click menu and in the tray's own menu
            onPressAndHold: root.osk.forceActivate()
        }
    }

    Plasmoid.contextualActions: [
        PlasmaCore.Action {
            text: i18n("Show the keyboard now")
            icon.name: "input-keyboard-virtual-show-symbolic"
            enabled: root.osk.available && !root.osk.visible
            onTriggered: root.osk.forceActivate()
        },
        PlasmaCore.Action {
            isSeparator: true
        },
        PlasmaCore.Action {
            text: i18n("Open by itself when a text field is tapped")
            checkable: true
            checked: root.osk.mode === Keyboards.KWinVirtualKeyboard.NonMouseInput
            onTriggered: root.osk.mode = Keyboards.KWinVirtualKeyboard.NonMouseInput
        },
        PlasmaCore.Action {
            text: i18n("Open by itself with the mouse and touchpad too")
            checkable: true
            checked: root.osk.mode === Keyboards.KWinVirtualKeyboard.AnyInput
            onTriggered: root.osk.mode = Keyboards.KWinVirtualKeyboard.AnyInput
        },
        PlasmaCore.Action {
            text: i18n("Never open by itself")
            checkable: true
            checked: root.osk.mode === Keyboards.KWinVirtualKeyboard.Never
            onTriggered: root.osk.mode = Keyboards.KWinVirtualKeyboard.Never
        }
    ]

    PlasmaCore.Action {
        id: settingsAction
        text: i18n("Configure On-Screen Keyboard…")
        icon.name: "settings-configure"
        onTriggered: KCMLauncher.openSystemSettings("kcm_virtualkeyboard")
    }
    Component.onCompleted: Plasmoid.setInternalAction("configure", settingsAction)
}
