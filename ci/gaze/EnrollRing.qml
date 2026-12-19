// SPDX-License-Identifier: MIT
// Surface Overdrive: the ring over the camera's picture while a face is enrolled (owner, 2026-12-19: the oval and the dots that
// gazed drew on the face were ugly, and the picture froze at every capture).
// Fine marks around a round opening, outside of which the picture is a little darker; the marks fill up as the poses are taken.
// At each capture the front camera gives way to the infrared one for about a second (they cannot run together) and no picture
// comes: "capturing" then flashes the opening white like a camera's flash and keeps it lit, breathing, until the picture is back,
// with a light running around the ring. The still picture is hidden meanwhile (the page blurs what is left around the opening).
import QtQuick

Item {
    id: ring

    property real progress: 0           // 0..1, the poses taken
    property bool faceOk: true          // false while the page has something to say about the face (too far, too dark...)
    property bool capturing: false
    property color accent: "#3daee9"
    readonly property int marks: 72
    readonly property real opening: Math.min(width, height) * 0.8
    property real sweep: 0
    property real breath: 0

    Behavior on progress { NumberAnimation { duration: 500; easing.type: Easing.OutCubic } }
    NumberAnimation on sweep {
        from: 0; to: 1; duration: 1100
        loops: Animation.Infinite
        running: ring.capturing && ring.visible
    }

    SequentialAnimation on breath {
        loops: Animation.Infinite
        running: ring.capturing && ring.visible
        NumberAnimation { from: 0; to: 1; duration: 700; easing.type: Easing.InOutSine }
        NumberAnimation { from: 1; to: 0; duration: 700; easing.type: Easing.InOutSine }
    }

    Rectangle {     // the flash: at once on, slowly off over the picture that is back
        id: flash
        anchors.centerIn: parent
        width: ring.opening + 2
        height: width
        radius: width / 2
        antialiasing: true
        color: Qt.tint("white", Qt.alpha(ring.accent, 0.04 + 0.16 * ring.breath))
        opacity: 0
        visible: opacity > 0
        states: State { name: "lit"; when: ring.capturing; PropertyChanges { target: flash; opacity: 1 } }
        transitions: [
            Transition { to: "lit"; NumberAnimation { property: "opacity"; duration: 90 } },
            Transition { from: "lit"; NumberAnimation { property: "opacity"; duration: 450; easing.type: Easing.OutQuad } }
        ]
    }
    Rectangle {     // darker outside the opening: a round frame thick enough to reach the corners
        readonly property real thick: ring.width
        anchors.centerIn: parent
        width: ring.opening + thick * 2
        height: width
        radius: width / 2
        color: "transparent"
        border.width: thick
        border.color: Qt.rgba(0, 0, 0, 0.42)
        antialiasing: true
    }
    Repeater {
        model: ring.marks
        Item {
            id: mark
            required property int index
            readonly property real at: index / ring.marks
            readonly property bool taken: at < ring.progress - 0.001
            // how near the running light is, behind it only: 1 at its head, 0 a third of a turn back
            readonly property real glow: ring.capturing ? Math.max(0, 1 - ((ring.sweep - at + 1) % 1) * 3) : 0
            anchors.centerIn: parent
            rotation: at * 360
            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter
                width: Math.max(2, ring.opening * 0.0075)
                height: ring.opening * (mark.taken || mark.glow > 0.05 ? 0.05 : 0.032)
                y: -ring.opening / 2 - height - ring.opening * 0.012
                radius: width / 2
                antialiasing: true
                color: mark.taken ? ring.accent : "white"
                opacity: Math.max(mark.glow, mark.taken ? 1 : ring.faceOk ? 0.75 : 0.35)
                Behavior on height { NumberAnimation { duration: 200 } }
                Behavior on color { ColorAnimation { duration: 300 } }
            }
        }
    }
}
