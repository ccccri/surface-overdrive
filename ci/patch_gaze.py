#!/usr/bin/env python3
"""Fit Gaze to the Surface Go. Unlike the Plasma patchers this one stops the build when its anchor is gone (D-029).

  patch_gaze.py source <tree>   Gaze refuses processors without AVX2 because the ONNX Runtime it ships needs it. The Pentium
                                4415Y has none: let it run when another runtime is named (GAZE_CPU_ORT_PATH, Fedora's picks its
                                code by processor). The command line and `gaze doctor` have no such variable: for them the
                                drop-in of gazed's unit that sets it counts too.

  patch_gaze.py kcm <tree>      Gaze's page in System Settings gets the switch of face unlock on this tablet at its top
                                (`overdrivectl face [on|off]`, src/overdrive/face.py): the owner wants it where Gaze is.

The settings (cameras, security) are not patched here: src/overdrive/face.py writes them, at build time and on the tablet.
"""
import shutil
import sys
from pathlib import Path

AVX = 'std::arch::is_x86_feature_detected!("avx2")'
DROPIN = "/usr/lib/systemd/system/gazed.service.d/50-surface-overdrive.conf"
AVX_PATCHED = (AVX + ' || std::env::var_os("GAZE_CPU_ORT_PATH").is_some()'
               ' || std::path::Path::new("%s").exists()' % DROPIN)


def patch_source(text):
    if AVX_PATCHED in text:
        return text
    if text.count(AVX) != 1:
        raise ValueError("the AVX2 check of gazed is not where it was")
    return text.replace(AVX, AVX_PATCHED)


# (file in integrations/kde/kcm, anchor, text inserted after the anchor)
KCM_MARK = "Surface Overdrive (ci/patch_gaze.py kcm)"
KCM = (
    ("gazekcm.h", "    Q_PROPERTY(QString testMessage READ testMessage NOTIFY testChanged)\n",
     "    // %s: face unlock's switch, {installed, enabled, daemon, led, busy, error}\n"
     "    Q_PROPERTY(QVariantMap surfaceFace READ surfaceFace NOTIFY surfaceFaceChanged)\n" % KCM_MARK),
    ("gazekcm.h", "    Q_INVOKABLE void testFace();\n",
     "    QVariantMap surfaceFace() const { return m_surfaceFace; }\n"
     "    Q_INVOKABLE void refreshSurfaceFace();\n"
     "    Q_INVOKABLE void setSurfaceFace(bool on);\n"),
    ("gazekcm.h", "    void testChanged();\n", "    void surfaceFaceChanged();\n"),
    ("gazekcm.h", "    QTimer m_testReset;\n", "    QVariantMap m_surfaceFace;\n    QString m_surfaceFaceError;\n"),
    ("gazekcm.cpp", "#include <QFile>\n", "#include <QJsonDocument>\n#include <QJsonObject>\n#include <QProcess>\n"),
    ("gazekcm.cpp", "K_PLUGIN_CLASS_WITH_JSON(GazeKcm, \"kcm_gaze.json\")\n", """
// %s: the state of face unlock on this tablet, from overdrivectl
void GazeKcm::refreshSurfaceFace()
{
    auto *process = new QProcess(this);
    connect(process, &QProcess::finished, this, [this, process]() {
        QVariantMap state = QJsonDocument::fromJson(process->readAllStandardOutput()).object().toVariantMap();
        state[QStringLiteral("busy")] = false;
        state[QStringLiteral("error")] = m_surfaceFaceError;
        m_surfaceFace = state;
        process->deleteLater();
        Q_EMIT surfaceFaceChanged();
    });
    process->start(QStringLiteral("/usr/bin/overdrivectl"), {QStringLiteral("face")});
}

// Turning it on or off asks for the administrator password (polkit); closing that prompt changes nothing and says nothing.
void GazeKcm::setSurfaceFace(bool on)
{
    m_surfaceFaceError.clear();
    m_surfaceFace[QStringLiteral("busy")] = true;
    m_surfaceFace[QStringLiteral("error")] = QString();
    Q_EMIT surfaceFaceChanged();
    auto *process = new QProcess(this);
    connect(process, &QProcess::finished, this, [this, process](int code) {
        const QString detail = QString::fromUtf8(process->readAllStandardError()).trimmed();
        if (code != 0 && code != 126 && code != 127)
            m_surfaceFaceError = detail.isEmpty() ? i18n("Face unlock could not be changed") : detail;
        process->deleteLater();
        refreshSurfaceFace();
        refresh(); // the daemon came or went
    });
    process->start(QStringLiteral("/usr/bin/overdrivectl"), {QStringLiteral("face"), on ? QStringLiteral("on") : QStringLiteral("off")});
}
""" % KCM_MARK),
    ("ui/main.qml", "    title: i18n(\"Enrolled Faces\")\n", "    Component.onCompleted: kcm.refreshSurfaceFace()\n"),
    ("ui/main.qml", "    header: ColumnLayout {\n        spacing: Kirigami.Units.smallSpacing\n", """
        // %s: face unlock on the lock and login screens of this tablet
        RowLayout {
            Layout.fillWidth: true
            visible: kcm.surfaceFace.installed === true
            QQC2.Switch {
                Layout.fillWidth: true
                text: i18n("Unlock with your face: lock and login screens, sudo, administrator prompts")
                enabled: kcm.surfaceFace.busy !== true
                checked: kcm.surfaceFace.enabled === true
                onToggled: {
                    kcm.setSurfaceFace(checked);
                    checked = Qt.binding(() => kcm.surfaceFace.enabled === true);
                }
            }
            QQC2.BusyIndicator {
                visible: kcm.surfaceFace.busy === true
                running: visible
                implicitHeight: Kirigami.Units.iconSizes.medium
            }
        }
        QQC2.Label {
            Layout.fillWidth: true
            visible: kcm.surfaceFace.installed === true
            wrapMode: Text.WordWrap
            font: Kirigami.Theme.smallFont
            color: Kirigami.Theme.disabledTextColor
            text: kcm.surfaceFace.busy === true
                  ? i18n("Changing… the first time, Gaze downloads its models: a few minutes.")
                  : kcm.surfaceFace.enabled !== true
                  ? i18n("The infrared camera recognizes you, in the light and in the dark, as Windows Hello did. The password, PIN and pattern keep working.")
                  : kcm.surfaceFace.daemon !== true
                  ? i18n("On, but Gaze is not running: turn it off and on again, or restart the tablet.")
                  : kcm.surfaceFace.led === "dark"
                  ? i18n("On. The last time, the infrared light lit nothing.")
                  : kcm.surfaceFace.led === "failed"
                  ? i18n("On. The last time, the infrared light could not be switched on.")
                  : i18n("On. Look at the tablet with open eyes; the infrared light flashes while it looks. On the login screen press Enter with the password field empty.")
        }
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: String(kcm.surfaceFace.error || "").length > 0
            type: Kirigami.MessageType.Error
            text: String(kcm.surfaceFace.error || "")
        }
""" % KCM_MARK),
    # the id of the current enrollment prompt (look-left, captured...), for the arrow drawn over the picture
    ("gazekcm.h", "    Q_PROPERTY(uint steps READ steps NOTIFY enrollChanged)\n",
     "    Q_PROPERTY(QString enrollPromptId READ enrollPromptId NOTIFY enrollChanged)\n"
     "    Q_PROPERTY(bool capturing READ capturing NOTIFY previewChanged)\n"),
    ("gazekcm.h", "    uint steps() const { return m_steps; }\n",
     "    QString enrollPromptId() const { return m_promptId; }\n    bool capturing() const { return m_capturing; }\n"),
    ("gazekcm.h", "    uint m_steps = 0;\n", "    QString m_promptId;\n    bool m_capturing = false;\n"),
    ("gazekcm.cpp", "    const QString id = args.at(4).toString();\n", "    m_promptId = id;\n"),
    ("gazekcm.cpp", "    m_prompt = i18n(\"Starting enrollment…\");\n", "    m_promptId.clear();\n    m_capturing = false;\n"),
    # an empty picture: the front camera gives way to the infrared one, none comes until it is back (PreviewStream::pause)
    ("gazekcm.cpp", "void GazeKcm::onPreviewFrame(const QDBusMessage &message)\n{\n"
                    "    if (m_enrollState != QLatin1String(\"running\") || message.arguments().isEmpty()) {\n        return;\n    }\n",
     "    m_capturing = message.arguments().at(0).toByteArray().isEmpty();\n"
     "    if (m_capturing) {\n        Q_EMIT previewChanged();\n        return;\n    }\n"),
)


# (file, text, replacement): the enrollment dialog fitted to the tablet (owner, 2026-12-08: black bars around the preview, the
# content could be dragged about and "Done" swung sideways)
KCM_REPLACE = (
    ("ui/main.qml", "import QtQuick.Layouts\n", "import QtQuick.Effects\nimport QtQuick.Layouts\n"),
    ("ui/main.qml",
     """        preferredWidth: Kirigami.Units.gridUnit * 22
""",
     """        // %s: as wide as the picture can be when it takes all the window's height left by the dialog's other lines (about 13 grid
        // units), so that the picture is as large as possible and fills the dialog's width with no black bars (owner, 2026-12-10)
        readonly property real overdriveAspect: previewImage.implicitHeight > 0 ? previewImage.implicitWidth / previewImage.implicitHeight : 4 / 3
        preferredWidth: Math.min(Kirigami.Units.gridUnit * 50, (parent ? parent.width : 1200) - Kirigami.Units.gridUnit * 2,
                                 Math.round(((parent ? parent.height : 750) - Kirigami.Units.gridUnit * 13) * overdriveAspect) + Kirigami.Units.gridUnit * 2)
""" % KCM_MARK),
    ("ui/main.qml",
     """            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: Kirigami.Units.gridUnit * 14
                visible: enrollDialog.started
                color: "black"
                radius: Kirigami.Units.cornerRadius
                clip: true

                Image {
                    anchors.fill: parent
                    source: kcm.preview
                    fillMode: Image.PreserveAspectFit
                    cache: false
                    visible: kcm.preview.length > 0
                }
                QQC2.BusyIndicator {
                    anchors.centerIn: parent
                    running: kcm.enrollState === "running" && kcm.preview.length === 0
                }
            }
""",
     """            Rectangle {
                // %s: across the whole dialog and exactly as high as the picture's shape asks: no black bars (the dialog's
                // width is chosen from the window's height above). The picture comes from the front camera (gazed marks the
                // face on it); an arrow shows which way to turn
                Layout.fillWidth: true
                Layout.preferredHeight: Math.round(width / enrollDialog.overdriveAspect)
                visible: enrollDialog.started
                color: "black"
                // square corners: the picture's own are square, and rounded ones showed only while no picture was there
                clip: true

                Image {
                    id: previewImage
                    anchors.fill: parent
                    source: kcm.preview
                    fillMode: Image.PreserveAspectCrop
                    cache: false
                    visible: kcm.preview.length > 0
                    // no new picture for a moment: the infrared camera is taking the face (EnrollRing.qml)
                    readonly property bool still: kcm.capturing || kcm.enrollState === "done" || kcm.enrollState === "failed"
                    layer.enabled: blurAmount > 0
                    property real blurAmount: still && enrollRing.visible ? 1 : 0
                    Behavior on blurAmount { NumberAnimation { duration: 120 } }
                    layer.effect: MultiEffect { blurEnabled: true; blurMax: 64; blurMultiplier: 1.5; blur: previewImage.blurAmount; autoPaddingEnabled: false }
                }
                EnrollRing {
                    id: enrollRing
                    anchors.fill: parent
                    visible: enrollDialog.started && kcm.preview.length > 0
                    target: kcm.enrollState === "done" ? 1 : kcm.steps > 0 ? kcm.progress / kcm.steps : 0
                    outcome: kcm.enrollState === "done" || kcm.enrollState === "failed" ? kcm.enrollState : ""
                    outcomeText: kcm.enrollState === "done" ? i18n("Your face is saved") : i18n("Not saved")
                    outcomeNote: kcm.enrollState === "done" ? i18n("Only numbers that describe it are kept, never a picture.") : ""
                    faceOk: kcm.faceHint.length === 0
                    capturing: previewImage.still
                    capturingText: i18n("Capturing your face…")
                    takenText: i18n("Captured")
                    accent: Kirigami.Theme.highlightColor
                }
                QQC2.BusyIndicator {
                    anchors.centerIn: parent
                    running: kcm.enrollState === "running" && kcm.preview.length === 0
                }
                Kirigami.Icon {
                    id: turnArrow
                    readonly property string pose: kcm.enrollPromptId
                    visible: kcm.enrollState === "running"
                             && !previewImage.still
                             && (pose === "look-left" || pose === "look-right" || pose === "look-up" || pose === "look-down")
                    // the picture is a mirror: "look left" points to the screen's left
                    source: pose === "look-left" ? "go-previous-symbolic" : pose === "look-right" ? "go-next-symbolic"
                          : pose === "look-up" ? "go-up-symbolic" : "go-down-symbolic"
                    color: "white"
                    implicitWidth: Kirigami.Units.iconSizes.huge
                    implicitHeight: Kirigami.Units.iconSizes.huge
                    x: pose === "look-left" ? Kirigami.Units.largeSpacing
                     : pose === "look-right" ? parent.width - width - Kirigami.Units.largeSpacing : (parent.width - width) / 2
                    y: pose === "look-up" ? Kirigami.Units.largeSpacing
                     : pose === "look-down" ? parent.height - height - Kirigami.Units.largeSpacing : (parent.height - height) / 2
                    SequentialAnimation on opacity {
                        loops: Animation.Infinite
                        running: turnArrow.visible
                        NumberAnimation { from: 0.95; to: 0.35; duration: 700 }
                        NumberAnimation { from: 0.35; to: 0.95; duration: 700 }
                    }
                }
            }
""" % KCM_MARK),
    ("ui/main.qml",
     """        onClosed: kcm.stopEnroll()
""",
     """        onClosed: kcm.stopEnroll()
        // %s: on a touch screen the dialog's content could be dragged and bounced even when it fitted; now it moves only up
        // and down, only when it does not fit, and stops at its ends
        onOpened: {
            const flick = enrollDialog.contentItem ? enrollDialog.contentItem.contentItem : null;
            if (flick && flick.boundsBehavior !== undefined) {
                flick.boundsBehavior = Flickable.StopAtBounds;
                flick.flickableDirection = Flickable.VerticalFlick;
                flick.interactive = Qt.binding(() => flick.contentHeight > flick.height + 1);
            }
        }
""" % KCM_MARK),
)


# our own files beside the page (ci/gaze/): CMake takes every file of ui/
KCM_NEW = ("EnrollRing.qml",)


def patch_kcm(texts):
    """{file: text} with the switch added; raises ValueError when an anchor is not there exactly once."""
    out = dict(texts)
    if KCM_MARK in out.get("ui/main.qml", ""):
        # a page patched by an older version of this file must not pass for done (2026-12-19: an old ring-less page was installed)
        if any(replacement not in out[name] for name, _, replacement in KCM_REPLACE):
            raise ValueError("patched by another version of this script: start from Gaze's own files")
        return out
    for name, anchor, insert in KCM:
        text = out[name]
        if text.count(anchor) != 1:
            raise ValueError("%s: the anchor %r is not there once" % (name, anchor.strip()[:60]))
        if name == "ui/main.qml" and anchor.startswith("    title:"):
            out[name] = text.replace(anchor, insert + anchor)   # before the title
        else:
            out[name] = text.replace(anchor, anchor + insert)
    for name, text, replacement in KCM_REPLACE:
        if out[name].count(text) != 1:
            raise ValueError("%s: the text %r is not there once" % (name, text.strip()[:60]))
        out[name] = out[name].replace(text, replacement)
    return out


def main(argv):
    if len(argv) != 2 or argv[0] not in ("source", "kcm"):
        print(__doc__, file=sys.stderr)
        return 2
    tree = Path(argv[1])
    try:
        if argv[0] == "source":
            path = tree / "crates/gaze-core/src/cpu.rs"
            path.write_text(patch_source(path.read_text()))
        else:
            path = tree / "integrations/kde/kcm"
            names = {name for name, _, _ in KCM + KCM_REPLACE}
            for name, text in patch_kcm({n: (path / n).read_text() for n in names}).items():
                (path / name).write_text(text)
            for new in KCM_NEW:
                shutil.copyfile(Path(__file__).resolve().parent / "gaze" / new, path / "ui" / new)
    except (OSError, ValueError) as e:
        print("error: %s: %s" % (path, e), file=sys.stderr)
        return 1
    print("patched: %s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
