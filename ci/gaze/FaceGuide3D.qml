// Surface Overdrive (ci/patch_gaze.py kcm): the enrollment guide. A plain head turns the way the user should turn, seen as
// in a mirror, with a ring that fills as poses are captured. It replaces the infrared picture, which the owner found
// unpleasant to look at (2026-12-08). Built from Qt Quick 3D's primitive shapes: no model file, nothing to license.
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick3D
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

    View3D {
        id: view
        anchors.centerIn: parent
        width: ring.width * 0.86
        height: width
        environment: SceneEnvironment {
            backgroundMode: SceneEnvironment.Transparent
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.High
        }

        PerspectiveCamera { position: Qt.vector3d(0, -10, 205); clipNear: 10; clipFar: 1000 }
        DirectionalLight { eulerRotation: Qt.vector3d(-30, -25, 0); brightness: 1.1 }
        DirectionalLight { eulerRotation: Qt.vector3d(10, 40, 0); brightness: 0.35 }
        DirectionalLight { eulerRotation: Qt.vector3d(0, 180, 0); brightness: 0.2 }   // rim from behind

        Node {
            id: head
            y: 10
            eulerRotation.x: guide.pitch
            eulerRotation.y: guide.yaw
            Behavior on eulerRotation.x { NumberAnimation { duration: 650; easing.type: Easing.InOutCubic } }
            Behavior on eulerRotation.y { NumberAnimation { duration: 650; easing.type: Easing.InOutCubic } }

            PrincipledMaterial { id: skinMat; baseColor: guide.skin; roughness: 0.55; metalness: 0 }
            PrincipledMaterial { id: eyeMat; baseColor: Qt.darker(guide.skin, 1.9); roughness: 0.35 }

            // a mannequin's head, sized so that every feature stands out of the skull (radii: 43, 52.5, 47.5)
            Model { source: "#Sphere"; scale: Qt.vector3d(0.86, 1.05, 0.95); materials: skinMat }
            Model { source: "#Sphere"; position: Qt.vector3d(0, -30, 6); scale: Qt.vector3d(0.7, 0.66, 0.78); materials: skinMat }
            Model { source: "#Sphere"; position: Qt.vector3d(0, -6, 45); scale: Qt.vector3d(0.1, 0.2, 0.16); materials: skinMat }
            Model { source: "#Sphere"; position: Qt.vector3d(-16, 8, 43); scale: Qt.vector3d(0.1, 0.06, 0.06); materials: eyeMat }
            Model { source: "#Sphere"; position: Qt.vector3d(16, 8, 43); scale: Qt.vector3d(0.1, 0.06, 0.06); materials: eyeMat }
            Model { source: "#Sphere"; position: Qt.vector3d(0, -27, 44); scale: Qt.vector3d(0.18, 0.03, 0.05); materials: eyeMat }
            Model { source: "#Sphere"; position: Qt.vector3d(-42, 0, 0); scale: Qt.vector3d(0.08, 0.2, 0.14); materials: skinMat }
            Model { source: "#Sphere"; position: Qt.vector3d(42, 0, 0); scale: Qt.vector3d(0.08, 0.2, 0.14); materials: skinMat }
            // neck
            Model { source: "#Cylinder"; position: Qt.vector3d(0, -78, -4); scale: Qt.vector3d(0.38, 0.45, 0.38); materials: skinMat }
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
