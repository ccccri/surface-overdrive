"""ci/patch_gaze.py: the AVX2 gate of Gaze."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("patch_gaze", Path(__file__).resolve().parents[1] / "ci" / "patch_gaze.py")
patch_gaze = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patch_gaze)

CPU = '    {\n        std::arch::is_x86_feature_detected!("avx2")\n    }\n'


class GazePatchTest(unittest.TestCase):
    def test_source_once_and_again(self):
        once = patch_gaze.patch_source(CPU)
        self.assertIn('|| std::env::var_os("GAZE_CPU_ORT_PATH").is_some()', once)
        self.assertIn('std::path::Path::new("/usr/lib/systemd/system/gazed.service.d/50-surface-overdrive.conf")', once)
        self.assertEqual(patch_gaze.patch_source(once), once)

    def test_source_changed_upstream_stops(self):
        with self.assertRaises(ValueError):
            patch_gaze.patch_source("fn supports_inference() -> bool { true }\n")


    def test_dropin_exists(self):
        self.assertTrue((Path(__file__).resolve().parents[1] / "image/rootfs" / patch_gaze.DROPIN.lstrip("/")).is_file())


class KcmPatchTest(unittest.TestCase):
    TEXTS = {
        "gazekcm.h": ("    Q_PROPERTY(QString testMessage READ testMessage NOTIFY testChanged)\n    Q_INVOKABLE void testFace();\n"
                      "    void testChanged();\n    QTimer m_testReset;\n"
                      "    Q_PROPERTY(uint steps READ steps NOTIFY enrollChanged)\n"
                      "    uint steps() const { return m_steps; }\n    uint m_steps = 0;\n"),
        "gazekcm.cpp": ('#include <QFile>\nK_PLUGIN_CLASS_WITH_JSON(GazeKcm, "kcm_gaze.json")\n'
                        '    m_prompt = i18n("Starting enrollment…");\n'
                        "    const QString id = args.at(4).toString();\n"
                        "void GazeKcm::onPreviewFrame(const QDBusMessage &message)\n{\n"
                        '    if (m_enrollState != QLatin1String("running") || message.arguments().isEmpty()) {\n        return;\n    }\n'),
        "ui/main.qml": ('import QtQuick.Layouts\n    title: i18n("Enrolled Faces")\n    header: ColumnLayout {\n        spacing: Kirigami.Units.smallSpacing\n'
                        "        preferredWidth: Kirigami.Units.gridUnit * 22\n"
                        "        onClosed: kcm.stopEnroll()\n"
                        "            Rectangle {\n"
                        "                Layout.fillWidth: true\n"
                        "                Layout.preferredHeight: Kirigami.Units.gridUnit * 14\n"
                        "                visible: enrollDialog.started\n"
                        '                color: "black"\n'
                        "                radius: Kirigami.Units.cornerRadius\n"
                        "                clip: true\n"
                        "\n"
                        "                Image {\n"
                        "                    anchors.fill: parent\n"
                        "                    source: kcm.preview\n"
                        "                    fillMode: Image.PreserveAspectFit\n"
                        "                    cache: false\n"
                        "                    visible: kcm.preview.length > 0\n"
                        "                }\n"
                        "                QQC2.BusyIndicator {\n"
                        "                    anchors.centerIn: parent\n"
                        '                    running: kcm.enrollState === "running" && kcm.preview.length === 0\n'
                        "                }\n"
                        "            }\n"
                        "                Item { Layout.fillWidth: true }\n"
                        "                QQC2.Button {\n"),
    }

    def test_switch_once_and_again(self):
        out = patch_gaze.patch_kcm(self.TEXTS)
        self.assertIn("Q_INVOKABLE void setSurfaceFace(bool on);", out["gazekcm.h"])
        self.assertIn('QStringLiteral("/usr/bin/overdrivectl")', out["gazekcm.cpp"])
        self.assertIn("#include <QProcess>", out["gazekcm.cpp"])
        qml = out["ui/main.qml"]
        self.assertLess(qml.index("refreshSurfaceFace()"), qml.index('title: i18n("Enrolled Faces")'))
        self.assertLess(qml.index("header: ColumnLayout"), qml.index("kcm.setSurfaceFace(checked)"))
        self.assertIn("gridUnit * 50", qml)                                 # a wide dialog
        self.assertIn("Layout.preferredHeight: Math.round(width / enrollDialog.overdriveAspect)", qml)                                      # that fits the tablet's screen without scrolling
        self.assertIn("source: kcm.preview", qml)                            # the camera's picture
        self.assertIn('pose === "look-left" ? "go-previous-symbolic"', qml)  # an arrow over it
        self.assertIn("EnrollRing {", qml)                                  # the ring over it, and the blur while the infrared camera works
        self.assertIn("import QtQuick.Effects", qml)
        self.assertIn("m_promptId = id;", out["gazekcm.cpp"])
        self.assertIn("m_capturing = message.arguments().at(0).toByteArray().isEmpty();", out["gazekcm.cpp"])
        self.assertIn("READ capturing", out["gazekcm.h"])
        self.assertIn("READ enrollPromptId", out["gazekcm.h"])
        self.assertIn("Flickable.StopAtBounds", qml)                       # no dragging about
        self.assertNotIn("gridUnit * 14", qml)
        self.assertEqual(patch_gaze.patch_kcm(out), out)

    def test_changed_upstream_stops(self):
        texts = dict(self.TEXTS, **{"gazekcm.cpp": "#include <QFile>\n"})
        with self.assertRaises(ValueError):
            patch_gaze.patch_kcm(texts)


class RepositoryKeyTest(unittest.TestCase):
    def test_only_a_public_key(self):
        """The file is excluded from the secret scan (team/handoff.json): it must stay a public key."""
        text = (Path(__file__).resolve().parents[1] / "ci" / "gundulabs-repo.asc").read_text()
        self.assertIn("BEGIN PGP PUBLIC KEY BLOCK", text)
        self.assertNotIn("PRIVATE", text)


if __name__ == "__main__":
    unittest.main()
