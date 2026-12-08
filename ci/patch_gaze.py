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
                text: i18n("Unlock the lock and login screens with your face")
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
)


# (file, text, replacement): the enrollment dialog fitted to the tablet (owner, 2026-12-08: black bars around the preview, the
# content could be dragged about and "Done" swung sideways)
KCM_REPLACE = (
    ("ui/main.qml",
     """        preferredWidth: Kirigami.Units.gridUnit * 22
""",
     """        // %s: large, so that the face can be centred (it was 22 units wide)
        preferredWidth: Math.min(Kirigami.Units.gridUnit * 44, (parent ? parent.width : 1200) - Kirigami.Units.gridUnit * 2)
""" % KCM_MARK),
    ("ui/main.qml",
     """                Layout.fillWidth: true
                Layout.preferredHeight: Kirigami.Units.gridUnit * 14
                visible: enrollDialog.started
                color: "black"
""",
     """                // %s: the whole frame in its own shape (4:3 from the infrared camera), no black bars, as large as the
                // dialog allows without making it scroll on the tablet's screen
                readonly property real ratio: previewImage.implicitWidth > 0 ? previewImage.implicitHeight / previewImage.implicitWidth : 3 / 4
                readonly property real widest: Math.min(enrollDialog.preferredWidth - enrollDialog.leftPadding - enrollDialog.rightPadding,
                                                        (enrollDialog.parent ? enrollDialog.parent.height : 800) * 0.55 / ratio)
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: Math.round(widest)
                Layout.preferredHeight: Math.round(widest * ratio)
                visible: enrollDialog.started
                color: "black"
""" % KCM_MARK),
    ("ui/main.qml",
     """                    fillMode: Image.PreserveAspectFit
                    cache: false
""",
     """                    id: previewImage
                    fillMode: Image.PreserveAspectFit
                    cache: false
"""),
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


def patch_kcm(texts):
    """{file: text} with the switch added; raises ValueError when an anchor is not there exactly once."""
    out = dict(texts)
    if KCM_MARK in out.get("ui/main.qml", ""):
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
    except (OSError, ValueError) as e:
        print("error: %s: %s" % (path, e), file=sys.stderr)
        return 1
    print("patched: %s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
