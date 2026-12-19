#!/usr/bin/env python3
"""Make Plasma's lock screen usable with a finger.

The lock screen shows the password field when the mouse moves and hides it when the mouse leaves. A finger arrives as a mouse that is
pressed and then leaves at once, so on a tablet the password field shows while swiping and is gone the moment the finger lifts. This
changes the lock screen so that after a touch
  - lifting the finger does not hide the password field, which goes away after the usual ten seconds without input, and
  - it stays for as long as the on-screen keyboard is open or something is typed, as it does with a mouse over the screen.
It also adds Restart, Shut Down and Log Out to the actions of the lock screen (Plasma offers Sleep and Switch User only).

Face unlock looks before the swipe (PRESCAN): with only the clock on screen, the face authenticator (Gaze, through the
noninteractive PAM stack) looks for 2.5 s every 6 s for a minute after the lock and after the prompt hides. A face found then does
not open the session by itself: it opens at the swipe, as on a phone, for 10 s. Gaze's messages do not raise the prompt
meanwhile. Locking while looking at the screen therefore does not unlock it again (owner, 2026-12-11).

The file belongs to Fedora's plasma-desktop package, so it is edited in the image build. When its layout changes the file is left as it
is and the build goes on with a warning: the lock screen then behaves like the stock one.

usage: patch_lockscreen.py [path]
"""
import sys
from pathlib import Path

DEFAULT = "/usr/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen/LockScreenUi.qml"
MARK = "// Surface Overdrive:"

CHANGES = [
    ("""        property bool blockUI: containsMouse && (""",
     """        %s a finger leaves no pointer behind, so once the screen was touched, lifting the finger is not the mouse going away
        property bool touched: false
        // which of Restart / Shut Down / Log Out was tapped once and waits for the second tap that confirms it
        property string armed: ""
        property bool blockUI: (containsMouse || touched) && (""" % MARK),
    [("""        onExited: {
            uiVisible = false;
        }
""",
     """        onExited: {
            if (!touched) {
                uiVisible = false;
            }
        }
        PointHandler {
            acceptedDevices: PointerDevice.TouchScreen
            onActiveChanged: {
                if (active) {
                    lockScreenRoot.touched = true;
                    lockScreenRoot.uiVisible = true;
                }
                fadeoutTimer.restart();
            }
        }
        Timer { id: disarm; interval: 4000; onTriggered: lockScreenRoot.armed = "" }
"""),
     # Plasma 6.8 has no onExited any more (lifting the finger no longer hides the field), the rest still applies
     ("""        Timer {
            id: fadeoutTimer
""",
      """        PointHandler {
            acceptedDevices: PointerDevice.TouchScreen
            onActiveChanged: {
                if (active) {
                    lockScreenRoot.touched = true;
                    lockScreenRoot.uiVisible = true;
                }
                fadeoutTimer.restart();
            }
        }
        Timer { id: disarm; interval: 4000; onTriggered: lockScreenRoot.armed = "" }
        Timer {
            id: fadeoutTimer
""")],
    # Restart, Shut Down and Log Out next to Sleep and Switch User. Nobody has typed the password at this point, so each
    # asks for a second tap within four seconds: a touch by accident (the tablet in a bag) does not switch it off.
    # "Tap Again" and no more: "Tap Again to Restart" wrapped onto a second line, over "Use Password" below (owner, 2026-12-19)
    ("""                        visible: sessionManagement.canSwitchUser
                    }
                ]
""",
     """                        visible: sessionManagement.canSwitchUser
                    },
                    ActionButton {
                        text: lockScreenRoot.armed === "reboot" ? "Tap Again" : "Restart"
                        icon.name: "system-reboot"
                        visible: sessionManagement.canReboot
                        onClicked: {
                            if (lockScreenRoot.armed === "reboot") sessionManagement.requestReboot(SessionManagement.ConfirmationMode.Skip);
                            else { lockScreenRoot.armed = "reboot"; disarm.restart(); }
                        }
                    },
                    ActionButton {
                        text: lockScreenRoot.armed === "shutdown" ? "Tap Again" : "Shut Down"
                        icon.name: "system-shutdown"
                        visible: sessionManagement.canShutdown
                        onClicked: {
                            if (lockScreenRoot.armed === "shutdown") sessionManagement.requestShutdown(SessionManagement.ConfirmationMode.Skip);
                            else { lockScreenRoot.armed = "shutdown"; disarm.restart(); }
                        }
                    },
                    ActionButton {
                        text: lockScreenRoot.armed === "logout" ? "Tap Again" : "Log Out"
                        icon.name: "system-log-out"
                        visible: sessionManagement.canLogout
                        onClicked: {
                            if (lockScreenRoot.armed === "logout") sessionManagement.requestLogout(SessionManagement.ConfirmationMode.Skip);
                            else { lockScreenRoot.armed = "logout"; disarm.restart(); }
                        }
                    }
                ]
"""),
    [("""                    lockScreenRoot.uiVisible = false;
                }
            }
        }
""",
      """                    lockScreenRoot.uiVisible = false;
                    lockScreenRoot.touched = false;
                }
            }
        }
"""),
     # Plasma 6.8: the fadeout timer also hides the password text
     ("""                    mainBlock.mainPasswordBox.showPassword = false;
                    lockScreenRoot.uiVisible = false;
""",
      """                    mainBlock.mainPasswordBox.showPassword = false;
                    lockScreenRoot.uiVisible = false;
                    lockScreenRoot.touched = false;
""")],
    # With a finger the on-screen keyboard opens at once and covers the large action buttons. The strip at the very bottom stays
    # in sight under the keyboard: while the keyboard is open, the same actions sit there as small buttons.
    ("""            Item {
                Layout.fillWidth: true
            }

            Battery {}
""",
     """            Item {
                Layout.fillWidth: true
            }
            Repeater {
                model: !inputPanel.keyboardActive ? [] : [
                    { id: "sleep", text: "Sleep", icon: "system-suspend", can: sessionManagement.canSuspend },
                    { id: "reboot", text: "Restart", icon: "system-reboot", can: sessionManagement.canReboot },
                    { id: "shutdown", text: "Shut Down", icon: "system-shutdown", can: sessionManagement.canShutdown },
                    { id: "logout", text: "Log Out", icon: "system-log-out", can: sessionManagement.canLogout }
                ].filter(a => a.can)
                delegate: PlasmaComponents3.ToolButton {
                    focusPolicy: Qt.TabFocus
                    Layout.fillHeight: true
                    icon.name: modelData.icon
                    text: lockScreenRoot.armed === modelData.id ? "Tap Again" : modelData.text
                    onClicked: {
                        if (modelData.id === "sleep") { sessionManagement.suspend(); return; }
                        if (lockScreenRoot.armed !== modelData.id) { lockScreenRoot.armed = modelData.id; disarm.restart(); return; }
                        if (modelData.id === "reboot") sessionManagement.requestReboot(SessionManagement.ConfirmationMode.Skip);
                        else if (modelData.id === "shutdown") sessionManagement.requestShutdown(SessionManagement.ConfirmationMode.Skip);
                        else sessionManagement.requestLogout(SessionManagement.ConfirmationMode.Skip);
                    }
                }
            }
            Item {
                Layout.fillWidth: true
            }

            Battery {}
"""),
]


PRESCAN_MARK = "prescanOn"
PRESCAN = [
    ("""        lockScreenRoot.uiVisible = true
    }

    property string pendingPassword
""",
     """        // Surface Overdrive: while face unlock looks before the swipe, its messages do not raise the prompt
        if (!lockScreenRoot.prescanOn || lockScreenRoot.touched) {
            lockScreenRoot.uiVisible = true
        }
    }

    property string pendingPassword
"""),
    ("""            authenticator.stopAuthenticating()

            if (!lockScreenUi.expectingPrompt) {
""",
     """            authenticator.stopAuthenticating()
            // Surface Overdrive: a face found before the swipe opens the session at the swipe (prescan below)
            if (!lockScreenRoot.uiVisible && !authenticator.hadPrompt) {
                lockScreenRoot.faceReady = true;
                faceReadyEnd.restart();
                return;
            }

            if (!lockScreenUi.expectingPrompt) {
"""),
    ("""            if (uiVisible) {
                authenticator.startAuthenticating();
            } else {
                authenticator.stopAuthenticating();
            }
""",
     """            if (uiVisible && faceReady) {
                Qt.quit();      // Surface Overdrive: the face was found before the swipe
                return;
            }
            if (uiVisible) {
                authenticator.startAuthenticating();
            } else {
                // Surface Overdrive: the prompt hid: face unlock goes on looking for a minute (prescan), the rest stops
                prescanOn = true;
                prescanEnd.restart();
            }
"""),
    ("""            onTriggered: authenticator.startAuthenticating()
        }
""",
     """            onTriggered: authenticator.startAuthenticating()
        }
        // Surface Overdrive: face unlock before the swipe, 2.5 s every 6 s, for a minute after the lock or after the prompt hid; with
        // the prompt up it looks all the time (the heart beat above; owner, 2026-12-19)
        property bool prescanOn: true
        property bool faceReady: false
        Timer { id: prescanEnd; interval: 60000; running: true; onTriggered: lockScreenRoot.prescanOn = false }
        Timer { id: faceReadyEnd; interval: 10000; onTriggered: lockScreenRoot.faceReady = false }
        Timer {
            id: prescanPause
            interval: 2500
            onTriggered: if (!lockScreenRoot.uiVisible && !lockScreenRoot.faceReady) authenticator.stopAuthenticating()
        }
        Timer {
            interval: 6000
            repeat: true
            triggeredOnStart: true
            running: lockScreenRoot.prescanOn && !lockScreenRoot.uiVisible && !lockScreenRoot.faceReady && !authenticator.unlocked
            onTriggered: {
                authenticator.startAuthenticating();
                prescanPause.restart();
            }
            onRunningChanged: {
                if (!running) {
                    prescanPause.stop();
                }
                if (!running && !lockScreenRoot.uiVisible && !lockScreenRoot.faceReady) {
                    authenticator.stopAuthenticating();
                }
            }
        }
"""),
]


def keyboard_names(text, new):
    """Plasma 6.8 replaced the lock screen's on-screen keyboard loader (inputPanel) with KWin's keyboard."""
    if "inputPanel" not in text:
        new = new.replace("inputPanel.keyboardActive", "Keyboards.KWinVirtualKeyboard.visible")
    return new


def patch(text):
    """The changed text, or None when the file does not look like the one this was written for. A change is one (old, new)
    pair or a list of alternatives for different Plasma versions, the first that fits is taken."""
    # face unlock before the swipe: all of it or nothing (the rest of the patch does not depend on it)
    if PRESCAN_MARK not in text and all(text.count(old) == 1 for old, _ in PRESCAN):
        for old, new in PRESCAN:
            text = text.replace(old, new)
    if MARK in text and "property bool touched" in text:
        return text                                   # already done
    for change in CHANGES:
        options = change if isinstance(change, list) else [change]
        for old, new in options:
            if text.count(old) == 1:
                text = text.replace(old, keyboard_names(text, new))
                break
        else:
            return None
    return text


def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else DEFAULT)
    original = path.read_text()
    patched = patch(original)
    if patched is None:
        print("WARNING: the layout of %s changed, the lock screen is left as it is (password field hides when the finger lifts)" % path)
    elif patched != original:
        path.write_text(patched)
        print("patched", path)
    else:
        print("already patched", path)


if __name__ == "__main__":
    main()
