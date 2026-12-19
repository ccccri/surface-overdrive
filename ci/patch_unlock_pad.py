#!/usr/bin/env python3
"""Put the PIN keypad or pattern dots (image/rootfs/usr/share/surface-overdrive/unlock/UnlockPad.qml) under the user on the lock screen
and on the login screen.

The pad itself lives in its own file, loaded at run time; the screens get a Loader for it, hide their password field while the pad is
in use, and give the pad what it needs: the user, the text of the password field (the pad edits that field, so the screen logs in
with it exactly as with a typed password) and the news of a wrong try.

  lockscreen   MainBlock.qml of Plasma's lock screen (plasma-desktop's look and feel, patched in the image build)
  lockscreen-footer  LockScreenUi.qml of the lock screen: its keyboard button hides while the pad is in use
  login        Login.qml in the source tree of plasma-login-manager (compiled into the greeter, see ci/build_srpm.sh)

When a file has a layout this was not written for, it is left alone with a warning: that screen then has the password field only.

usage: patch_unlock_pad.py lockscreen|lockscreen-footer|login [path]
"""
import sys
from pathlib import Path

MARK = "// Surface Overdrive:"
PAD = "file:///usr/share/surface-overdrive/unlock/UnlockPad.qml"

FIELD_ROW = """    RowLayout {
        Layout.fillWidth: true

        PlasmaExtras.PasswordField {
            id: passwordBox
"""
FIELD_ROW_NEW = """    RowLayout {
        Layout.fillWidth: true
        %s the pad below takes the place of the password field while it is in use; disabled too, so that the field
        // does not keep the focus and bring up the on-screen keyboard over the pad
        visible: !overdrivePad.padActive
        enabled: !overdrivePad.padActive

        PlasmaExtras.PasswordField {
            id: passwordBox
""" % MARK

LOADER = """    %(mark)s the keypad of a PIN or the dots of a pattern, when the user chose one (/usr/share/surface-overdrive/unlock/UnlockPad.qml).
    // While it is in use the face and name of the user give way to it: the pad shows the name itself and the column of the prompts
    // moves up into their place (moving the column, not the pad: a screen delivers touches only inside the item that holds them),
    // so that the classic keypad fits above the actions.
    Item {
        id: overdrivePadSlot
        readonly property real lift: overdrivePad.padActive && overdrivePad.users ? overdrivePad.users.height : 0
        Layout.alignment: Qt.AlignHCenter
        Layout.preferredWidth: overdrivePad.implicitWidth
        // all the room the screen has (the actions stay at the bottom), the pad in its middle
        Layout.preferredHeight: overdrivePad.padActive ? Math.max(overdrivePad.implicitHeight, overdrivePad.item.room) : overdrivePad.implicitHeight
        Loader {
            id: overdrivePad
            anchors.horizontalCenter: parent.horizontalCenter
            y: Math.max(0, (parent.height - height) / 2)
            readonly property bool padActive: item !== null && item.active
            // a keyboard left open by the password field would cover the pad
            onPadActiveChanged: {
                if (padActive) Qt.inputMethod.hide()
                roomSettle.restart()
            }
            readonly property Item users: %(users)s
            // The size of the keys or dots is worked out again only when the layout really changes (the tablet turned, the
            // window, the place of the column, the items around the pad; the message line is always one line high),
            // a moment after it settles, and only while the prompts are shown (owner, 2026-12-10 and 2026-12-18).
            property var roomNow: null
            property string geometry: ""
            onGeometryChanged: roomSettle.restart()
            Timer {
                id: roomSettle
                interval: 0      // the next turn of the event loop: one size per change of layout, at once
                onTriggered: {
                    const room = overdrivePad.item && overdrivePad.roomNow ? overdrivePad.roomNow() : null
                    if (room !== null) overdrivePad.item.room = room
                }
            }
            source: "%(pad)s"
            onLoaded: {
                item.user = Qt.binding(() => %(user)s)          // "": the user of this session
                item.code = Qt.binding(() => passwordBox.text)
                item.displayName = Qt.binding(() => overdrivePad.padActive && overdrivePad.users && overdrivePad.users.currentItem
                                              ? overdrivePad.users.currentItem.name : "")
                try {
                    // hidden and out of the way: on the login screen the list scrolls, and would take the drags of a pattern
                    overdrivePad.users.opacity = Qt.binding(() => overdrivePad.padActive ? 0 : 1)
                    overdrivePad.users.enabled = Qt.binding(() => !overdrivePad.padActive)
                    // the column of the prompts is at most ten grid units high, made for a password field: give the pad the room
                    // it needs (only taken when the screen has it; the action buttons below stay where they are)
                    // The other items next to the pad (the media controls of the lock screen, a message) are counted
                    // too: left out, they spilled over the action buttons (2026-10-28)
                    const inner = overdrivePadSlot.parent, box = inner.parent
                    // A message (Caps Lock, face not recognized, a failed login) counts as one line whatever it says, and never
                    // takes more: counted as it was, each new message made the keys or dots smaller and the next one bigger
                    // again (owner, 2026-12-10)
                    const natural = c => {
                        // a Loader is as high as what it shows: the media controls of the lock screen are loaded always and
                        // hidden while nothing plays, yet the Loader kept their height and took it from the pad (2026-12-18)
                        if (c instanceof Loader) return c.item && c.item.visible ? natural(c.item) : 0
                        if (c.wrapMode === undefined || c.lineCount === undefined || c.text === undefined) return c.implicitHeight
                        c.maximumLineCount = 1
                        c.elide = Text.ElideRight
                        const line = c.lineCount > 0 ? c.implicitHeight / c.lineCount : c.implicitHeight
                        return Math.ceil(line)
                    }
                    const others = () => {
                        let h = 0
                        for (let i = 0; i < inner.children.length; i++) {
                            const c = inner.children[i]
                            // the natural height: the height a layout gives them can depend on the pad itself (Plasma
                            // 6.8 put a session button in this column, and its height through the pad's room made the
                            // login screen lay itself out again forever: a whole core busy and no touch)
                            if (c !== overdrivePadSlot && c.visible && c.implicitHeight > 0) h += natural(c) + inner.spacing
                        }
                        return h
                    }
                    box.Layout.maximumHeight = Qt.binding(() => Math.max(Kirigami.Units.gridUnit * 10,
                                                                         overdrivePadSlot.Layout.preferredHeight + others() + Kirigami.Units.largeSpacing))
                    // and as wide as the pad (the column is made sixteen grid units wide at most, for a password field)
                    box.Layout.maximumWidth = Qt.binding(() => Math.max(Kirigami.Units.gridUnit * 16, overdrivePadSlot.Layout.preferredWidth))
                    const prompts = box.parent
                    prompts.anchors.topMargin = Qt.binding(() => Kirigami.Units.largeSpacing - overdrivePadSlot.lift)
                    // the column is: messages, (Plasma 6.8: the kind of authentication,) prompts, actions, filler, and it runs past
                    // the bottom of the screen. The pad gets the height from the top of the column to the bottom of the window that
                    // the other parts of the column and the bottom row of the screen (keyboard button, battery) leave, so that the
                    // actions stay above that row. The other parts are found around the prompts box, not by position: Plasma 6.8
                    // added a row, the box itself was taken for the actions and the pad's room then depended on its own height
                    // (the screen laid itself out again forever: a whole core busy, no touch, 2026-11-03).
                    const rest = () => {
                        let h = 0, n = 0
                        for (let i = 0; i < prompts.children.length; i++) {
                            const c = prompts.children[i]
                            if (c === box || !c.visible || c.implicitHeight <= 0) continue
                            h += natural(c); n++
                        }
                        return h + n * prompts.spacing
                    }
                    const top = () => { let y = 0; for (let i = prompts; i; i = i.parent) y += i.y; return y }
                    const win = () => prompts.Window.window
                    // Only while the prompts are shown: the lock screen stays loaded after an unlock and hides them until the next
                    // swipe, and hidden, every item counted as zero high (a giant pad after a relock, owner 2026-12-18).
                    overdrivePad.roomNow = () => !prompts.visible ? null
                        : (win() ? win().height : prompts.height) - top() - rest() - others() - Kirigami.Units.gridUnit * 3
                    overdrivePad.geometry = Qt.binding(() => [win() ? win().width : 0, win() ? win().height : prompts.height, top(),
                                                              overdrivePadSlot.lift, prompts.visible, prompts.visible ? rest() + others() : 0].join(" "))
                    roomSettle.restart()
                } catch (e) {
                    console.warn("Surface Overdrive: could not make room for the unlock pad:", e)
                }
            }
            // The login screen dims the list to 0.75 when it tries a login, which would bring the face back behind the pad:
            // whenever something sets the opacity of the list while the pad is in use, hide it again
            Connections {
                target: overdrivePad.users
                function onOpacityChanged() {
                    if (overdrivePad.padActive && overdrivePad.users.opacity !== 0)
                        overdrivePad.users.opacity = Qt.binding(() => overdrivePad.padActive ? 0 : 1)
                }
            }
            // inside the Loader: the column of the screen takes visual items only
            Connections {
                target: overdrivePad.item
                function onEdited(code) { passwordBox.text = code }
                function onSubmit() { if (passwordBox.text.length > 0) %(login)s }
                function onPasswordWanted() { Qt.callLater(() => passwordBox.forceActiveFocus()) }
            }
            Connections {
                target: %(auth)s
                %(failed)s
            }
        }
    }

"""

TARGETS = {
    "lockscreen": {
        "path": "/usr/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen/MainBlock.qml",
        "changes": [
            [(FIELD_ROW, FIELD_ROW_NEW),
             # Plasma 6.8 names the row (passwordLayout)
             (FIELD_ROW.replace("    RowLayout {\n", "    RowLayout {\n        id: passwordLayout\n"),
              FIELD_ROW_NEW.replace("    RowLayout {\n", "    RowLayout {\n        id: passwordLayout\n"))],
            ("    readonly property alias mainPasswordBox: passwordBox\n",
             "    readonly property alias mainPasswordBox: passwordBox\n"
             "    %s the PIN or pattern pad is in use (the lock screen hides its keyboard button then, see lockscreen-footer)\n"
             "    readonly property bool overdrivePadActive: overdrivePad.padActive\n" % MARK),
            # Gaze answers through the lock screen's fingerprint stack, so Plasma offered a fingerprint reader the Surface has
            # not; the owner wants no line there at all (2026-12-10): face unlock works without being told
            ("        kind: ScreenLocker.Authenticator.Fingerprint\n",
             "        kind: ScreenLocker.Authenticator.Fingerprint\n        visible: false %s no fingerprint reader; face unlock needs no hint\n" % MARK),
            ("    component FailableLabel : PlasmaComponents3.Label {\n",
             LOADER % dict(mark=MARK, pad=PAD, user='""', users="sessionManager.userList", login="sessionManager.startLogin()",
                           auth="authenticator",
                           failed="function onFailed(kind) { if (kind == 0 && overdrivePad.item) overdrivePad.item.failed() }")
             + "    component FailableLabel : PlasmaComponents3.Label {\n"),
        ],
    },
    # LockScreenUi.qml (after ci/patch_lockscreen.py): no keyboard button while the pad is in use. There is nothing to type
    # into then, and the keyboard it opened covered the pad and the buttons under it.
    "lockscreen-footer": {
        "path": "/usr/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen/LockScreenUi.qml",
        "changes": [
            [("                visible: inputPanel.status === Loader.Ready\n",
              "                %s nothing to type while the PIN or pattern pad is in use\n"
              "                visible: inputPanel.status === Loader.Ready && !mainBlock.overdrivePadActive\n" % MARK),
             # Plasma 6.8: the button is always there (KWin's keyboard)
             ("                id: virtualKeyboardButton\n",
              "                id: virtualKeyboardButton\n"
              "                %s nothing to type while the PIN or pattern pad is in use\n"
              "                visible: !mainBlock.overdrivePadActive\n" % MARK)],
            # Plasma 6.8 shows or hides the password row itself when an authentication method is chosen (also at start):
            # a plain assignment that undid the pad's hiding of it. Plasma 6.7 has no such line (nothing to change there).
            [("                                mainBlock.passwordInputVisible = passwordField\n",
              "                                %s the password row stays out of the way while the PIN or pattern pad is in use\n"
              "                                mainBlock.passwordInputVisible = Qt.binding(() => passwordField && !mainBlock.overdrivePadActive)\n" % MARK),
             ("            Battery {}\n", "            Battery {}\n")],
        ],
    },
    "login": {
        "path": None,
        "changes": [
            (FIELD_ROW, FIELD_ROW_NEW),
            ("    // Synchronise state\n",
             LOADER % dict(mark=MARK, pad=PAD, user="root.showUsernamePrompt ? userNameInput.text : root.userList.selectedUser",
                           users="root.showUsernamePrompt ? null : root.userList", login="root.startLogin()",
                           auth="PlasmaLogin.Authenticator",
                           failed="function onLoginFailed() { if (overdrivePad.item) overdrivePad.item.failed() }")
             + "    // Synchronise state\n"),
        ],
    },
}


def patch(text, target):
    """The changed text, the same text when already changed, None when the file does not look like the one this was written for."""
    changes = [c if isinstance(c, list) else [c] for c in TARGETS[target]["changes"]]
    if all(any(new in text for _, new in options) for options in changes):
        return text
    for options in changes:
        for old, new in options:
            if text.count(old) == 1:
                text = text.replace(old, new)
                break
        else:
            return None
    return text


def main(argv):
    if not argv or argv[0] not in TARGETS or (len(argv) < 2 and not TARGETS[argv[0]]["path"]):
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    path = Path(argv[1] if len(argv) > 1 else TARGETS[argv[0]]["path"])
    original = path.read_text()
    patched = patch(original, argv[0])
    if patched is None:
        print("WARNING: the layout of %s changed, that screen keeps the password field only (no PIN or pattern pad)" % path)
    elif patched != original:
        path.write_text(patched)
        print("patched", path)
    else:
        print("already patched", path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
