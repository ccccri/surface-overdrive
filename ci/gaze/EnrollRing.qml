// SPDX-License-Identifier: MIT
// Surface Overdrive: the ring over the camera's picture while a face is enrolled (owner, 2026-12-19: the oval and the dots that
// gazed drew on the face were ugly, and the picture froze at every capture).
// Fine marks around a round opening, outside of which the picture is a little darker; the marks fill up as the poses are taken.
// At each capture the front camera gives way to the infrared one for about a second (they cannot run together) and no picture
// comes: "capturing" then says so in the opening, over the still picture blurred and darkened, with a light running around the
// ring; a tick replaces the face as soon as the pose is taken.
import QtQuick
import org.kde.kirigami as Kirigami

Item {
    id: ring

    property real progress: target      // the same, animated
    property bool faceOk: true          // false while the page has something to say about the face (too far, too dark...)
    property bool capturing: false
    property color accent: "#3daee9"
    readonly property int marks: 72
    readonly property real opening: Math.min(width, height) * 0.8
    property real sweep: 0
    property real before: 0             // the poses taken when this capture began
    readonly property bool taken: capturing && target > before + 0.001
    property real target: 0             // 0..1, the poses taken
    property string capturingText
    property string takenText
    property string outcome: ""         // "done" or "failed" once the enrollment is over: the last picture is hidden the same way
    property string outcomeText
    property string outcomeNote
    readonly property bool covered: capturing || outcome.length > 0
    readonly property bool good: outcome === "done" || (outcome.length === 0 && taken)
    onCapturingChanged: if (capturing) before = target

    Behavior on progress { NumberAnimation { duration: 500; easing.type: Easing.OutCubic } }
    NumberAnimation on sweep {
        from: 0; to: 1; duration: 1100
        loops: Animation.Infinite
        running: ring.capturing && ring.visible && ring.outcome.length === 0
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
            readonly property real glow: ring.capturing && ring.outcome.length === 0 ? Math.max(0, 1 - ((ring.sweep - at + 1) % 1) * 3) : 0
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
    Rectangle {     // over the still picture: what is happening
        id: note
        anchors.centerIn: parent
        width: ring.opening + 2
        height: width
        radius: width / 2
        antialiasing: true
        color: Qt.rgba(0.06, 0.08, 0.1, 0.72)
        opacity: 0
        visible: opacity > 0
        states: State { name: "shown"; when: ring.covered; PropertyChanges { target: note; opacity: 1 } }
        transitions: [
            Transition { to: "shown"; NumberAnimation { property: "opacity"; duration: 120 } },
            Transition { from: "shown"; NumberAnimation { property: "opacity"; duration: 350; easing.type: Easing.OutQuad } }
        ]
        Column {
            anchors.centerIn: parent
            width: parent.width * 0.8
            spacing: Kirigami.Units.largeSpacing
            Kirigami.Icon {
                anchors.horizontalCenter: parent.horizontalCenter
                width: Math.round(ring.opening * 0.3)
                height: width
                source: ring.outcome === "failed" ? "window-close-symbolic" : ring.good ? "checkmark-symbolic" : "user-identity-symbolic"
                isMask: true
                color: ring.good ? ring.accent : "white"
                SequentialAnimation on opacity {
                    loops: Animation.Infinite
                    running: ring.capturing && !ring.taken && ring.outcome.length === 0
                    alwaysRunToEnd: true
                    NumberAnimation { to: 0.45; duration: 500; easing.type: Easing.InOutSine }
                    NumberAnimation { to: 1; duration: 500; easing.type: Easing.InOutSine }
                }
            }
            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                text: ring.outcome.length > 0 ? ring.outcomeText : ring.taken ? ring.takenText : ring.capturingText
                color: "white"
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.3
                font.bold: true
            }
            Text {
                width: parent.width
                visible: ring.outcome.length > 0 && text.length > 0
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                text: ring.outcomeNote
                color: "white"
                opacity: 0.8
                font.pointSize: Kirigami.Theme.defaultFont.pointSize
            }
        }
    }
}
