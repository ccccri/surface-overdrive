// SPDX-License-Identifier: MIT
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

// A keypad for a PIN: one dot per digit typed above the keys; with length set it tries the PIN at its last digit. The digits are
// not kept here: code comes from whoever owns them and every key asks for a new value (edited), so that the lock screen can keep
// the PIN in its password field. Used by UnlockPad.qml (lock and login screens) and by the Screen Locking page of System Settings.
ColumnLayout {
    id: pin

    property string code
    property real key: Kirigami.Units.gridUnit * 2.9
    // four keys wide and three rows high, Delete and 0 at the end of the first two rows: for a screen short of height
    property bool wide: false
    // digits of the PIN when known: it is tried as soon as the last one is typed, and there is no Enter key
    property int length: 0
    // the Enter key next to 0; a page with its own "Next" button turns it off
    property bool goKey: true
    readonly property int longest: length > 0 ? length : 12
    // the room between keys grows with them, as on a phone: about a fifth of a key
    // (less room between keys when the pad is short of height, so that the keys themselves can be bigger)
    property real gapRatio: 0.22
    readonly property real gap: Math.round(key * gapRatio)
    // height of the whole pad for a key size, and the key size that fills a height (used to make the pad as big as the screen allows)
    readonly property int rows: wide ? 3 : 4
    function heightFor(k) { return Kirigami.Units.gridUnit + spacing + rows * k + (rows - 1) * Math.round(k * gapRatio) }
    function keyFor(h) { return (h - Kirigami.Units.gridUnit - spacing) / (rows + (rows - 1) * gapRatio) }

    signal edited(string code)
    signal submit()

    spacing: Kirigami.Units.largeSpacing

    function type(digit) {
        if (code.length >= longest) return
        edited(code + digit)
        if (length > 0 && code.length === length) Qt.callLater(submit)
    }
    function erase() { edited(code.slice(0, -1)) }

    Row {
        Layout.alignment: Qt.AlignHCenter
        Layout.preferredHeight: Kirigami.Units.gridUnit
        spacing: Kirigami.Units.smallSpacing * 2
        Repeater {
            model: pin.code.length
            Rectangle {
                width: Math.max(Kirigami.Units.gridUnit * 0.6, pin.key * 0.16)
                height: width
                radius: width / 2
                color: Kirigami.Theme.textColor
            }
        }
    }

    Grid {
        Layout.alignment: Qt.AlignHCenter
        columns: pin.wide ? 4 : 3
        spacing: pin.gap
        Repeater {
            model: pin.wide ? ["1", "2", "3", "back", "4", "5", "6", "0", "7", "8", "9", "go"]
                            : ["1", "2", "3", "4", "5", "6", "7", "8", "9", "back", "0", "go"]
            delegate: QQC2.AbstractButton {
                id: keyButton
                required property string modelData
                readonly property bool digit: modelData.length === 1
                width: pin.key
                height: pin.key
                enabled: modelData !== "go" || pin.code.length >= 4
                visible: modelData !== "go" || (pin.length === 0 && pin.goKey)
                focusPolicy: Qt.NoFocus
                Accessible.name: modelData === "back" ? "Delete" : modelData === "go" ? "Done" : modelData
                // a key lights up at once under the finger and fades out after it, and gives a little, like a real button
                background: Rectangle {
                    radius: width / 2
                    color: Kirigami.Theme.textColor
                    opacity: keyButton.pressed ? 0.45 : keyButton.digit ? 0.12 : 0
                    Behavior on opacity {
                        enabled: !keyButton.pressed
                        NumberAnimation { duration: 320; easing.type: Easing.OutCubic }
                    }
                }
                // down quickly, back up with a little spring past the rest size (owner: "un pochettino più molleggiante")
                scale: pressed ? 0.9 : 1
                Behavior on scale {
                    NumberAnimation {
                        duration: keyButton.pressed ? 60 : 280
                        easing.type: keyButton.pressed ? Easing.OutQuad : Easing.OutBack
                        easing.overshoot: 2.2
                    }
                }
                contentItem: Item {
                    QQC2.Label {
                        anchors.centerIn: parent
                        visible: keyButton.digit
                        text: keyButton.modelData
                        font.pixelSize: Math.round(pin.key * 0.4)
                    }
                    Kirigami.Icon {
                        anchors.centerIn: parent
                        visible: !keyButton.digit
                        width: Math.max(Kirigami.Units.iconSizes.smallMedium, Math.round(pin.key * 0.36))
                        height: width
                        opacity: keyButton.enabled ? 1 : 0.4
                        source: keyButton.modelData === "back" ? "edit-clear-symbolic"
                                : (keyButton.LayoutMirroring.enabled ? "go-previous" : "go-next")
                    }
                }
                // on touch, not on release: the digit is there as the finger lands
                onPressed: {
                    if (modelData === "back") pin.erase()
                    else if (modelData === "go") pin.submit()
                    else pin.type(modelData)
                }
            }
        }
    }
}
