// Surface Overdrive (ci/patch_gaze.py kcm): the enrollment guide. A plain head turns the way the user should turn, seen as
// in a mirror, with a ring that fills as poses are captured. It replaces the infrared picture, which the owner found
// unpleasant to look at (2026-12-08). The bust is a CC0 model (see below).
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick3D
import QtQuick.Effects
import org.kde.kirigami as Kirigami

Item {
    id: guide

    // look-straight, look-left, look-right, look-up, look-down, captured, completed...
    readonly property string pose: kcm.enrollPromptId
    readonly property bool captured: pose === "captured" || kcm.enrollState === "done"
    property string lastLook: "look-straight"
    onPoseChanged: if (pose.startsWith("look-")) lastLook = pose

    // Degrees, checked on renders: a negative yaw turns the face to the screen's left, a negative pitch raises it. As in a
    // mirror: "look left" turns it to the screen's left.
    readonly property real yaw: lastLook === "look-left" ? -34 : lastLook === "look-right" ? 34 : 0
    readonly property real pitch: lastLook === "look-up" ? -24 : lastLook === "look-down" ? 24 : 0

    readonly property color skin: captured ? Qt.tint(Kirigami.Theme.backgroundColor, Qt.rgba(0.2, 0.75, 0.4, 0.55))
                                           : Qt.tint(Kirigami.Theme.backgroundColor, Qt.rgba(0.62, 0.66, 0.72, 0.75))

    // the ring: one tick per 1/60 of the way, lit as poses are captured
    Item {
        id: ring
        anchors.centerIn: parent
        width: Math.min(parent.width, parent.height) * 0.94
        height: width
        readonly property real done: kcm.steps > 0 ? kcm.progress / kcm.steps : 0
        Repeater {
            model: 60
            Rectangle {
                required property int index
                width: Math.max(2, ring.width / 110)
                height: ring.width * 0.07
                radius: width / 2
                x: ring.width / 2 - width / 2
                y: 0
                color: index / 60 < ring.done ? Kirigami.Theme.positiveTextColor : Kirigami.Theme.disabledTextColor
                opacity: index / 60 < ring.done ? 1 : 0.35
                Behavior on color { ColorAnimation { duration: 300 } }
                transform: Rotation { origin.x: width / 2; origin.y: ring.height / 2; angle: index * 6 }
            }
        }
    }

    // the bust inside a disc, like a profile picture: the disc's edge cuts the shoulders
    Item {
        id: disc
        anchors.centerIn: parent
        width: ring.width * 0.84
        height: width

        Rectangle {
            anchors.fill: parent
            radius: width / 2
            color: Kirigami.Theme.alternateBackgroundColor
        }
        Rectangle {
            id: discMask
            anchors.fill: parent
            radius: width / 2
            visible: false
            layer.enabled: true
        }
        View3D {
            id: view
            anchors.fill: parent
            layer.enabled: true
            layer.effect: MultiEffect {
                maskEnabled: true
                maskSource: discMask
                maskThresholdMin: 0.5
                maskSpreadAtMin: 1.0
            }
            environment: SceneEnvironment {
                backgroundMode: SceneEnvironment.Transparent
                antialiasingMode: SceneEnvironment.MSAA
                antialiasingQuality: SceneEnvironment.High
            }

            PerspectiveCamera { position: Qt.vector3d(0, 0, 122); clipNear: 10; clipFar: 1000 }
            DirectionalLight { eulerRotation: Qt.vector3d(-30, -25, 0); brightness: 1.1 }
            DirectionalLight { eulerRotation: Qt.vector3d(10, 40, 0); brightness: 0.35 }
            DirectionalLight { eulerRotation: Qt.vector3d(0, 180, 0); brightness: 0.2 }   // rim from behind

            Node {
                id: head
                eulerRotation.x: guide.pitch
                eulerRotation.y: guide.yaw
                Behavior on eulerRotation.x { NumberAnimation { duration: 650; easing.type: Easing.InOutCubic } }
                Behavior on eulerRotation.y { NumberAnimation { duration: 650; easing.type: Easing.InOutCubic } }

                // a mannequin's bust: "2 Human Head Basemeshes" by pistachio (OpenGameArt, CC0), smoothed by
                // tools/dev/head_mesh.py and converted by balsam; 100 units high, centred, lowered so that the head
                // is in the middle of the disc and turns about its own centre
                Model {
                    y: -23
                    source: "meshes/head.mesh"
                    materials: PrincipledMaterial { baseColor: guide.skin; roughness: 0.5; metalness: 0 }
                }
            }
        }
    }

    // where to turn, outside the ring, pulsing
    Kirigami.Icon {
        id: arrow
        visible: guide.pose === "look-left" || guide.pose === "look-right" || guide.pose === "look-up" || guide.pose === "look-down"
        source: guide.pose === "look-left" ? "go-previous-symbolic" : guide.pose === "look-right" ? "go-next-symbolic"
              : guide.pose === "look-up" ? "go-up-symbolic" : "go-down-symbolic"
        color: Kirigami.Theme.highlightColor
        implicitWidth: Kirigami.Units.iconSizes.huge
        implicitHeight: Kirigami.Units.iconSizes.huge
        // beside the ring: on the side to turn to, on the right for up and down
        x: guide.pose === "look-left" ? ring.x - width - Kirigami.Units.largeSpacing : ring.x + ring.width + Kirigami.Units.largeSpacing
        y: (guide.height - height) / 2
        SequentialAnimation on opacity {
            loops: Animation.Infinite
            running: arrow.visible
            NumberAnimation { from: 1; to: 0.3; duration: 700 }
            NumberAnimation { from: 0.3; to: 1; duration: 700 }
        }
    }
}
