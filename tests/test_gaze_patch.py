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
                      "    void testChanged();\n    QTimer m_testReset;\n"),
        "gazekcm.cpp": '#include <QFile>\nK_PLUGIN_CLASS_WITH_JSON(GazeKcm, "kcm_gaze.json")\n',
        "ui/main.qml": ('    title: i18n("Enrolled Faces")\n    header: ColumnLayout {\n        spacing: Kirigami.Units.smallSpacing\n'
                        "        preferredWidth: Kirigami.Units.gridUnit * 22\n"
                        "        onClosed: kcm.stopEnroll()\n"
                        "                Layout.fillWidth: true\n"
                        "                Layout.preferredHeight: Kirigami.Units.gridUnit * 14\n"
                        "                visible: enrollDialog.started\n"
                        '                color: "black"\n'
                        "                    fillMode: Image.PreserveAspectFit\n"
                        "                    cache: false\n"),
    }

    def test_switch_once_and_again(self):
        out = patch_gaze.patch_kcm(self.TEXTS)
        self.assertIn("Q_INVOKABLE void setSurfaceFace(bool on);", out["gazekcm.h"])
        self.assertIn('QStringLiteral("/usr/bin/overdrivectl")', out["gazekcm.cpp"])
        self.assertIn("#include <QProcess>", out["gazekcm.cpp"])
        qml = out["ui/main.qml"]
        self.assertLess(qml.index("refreshSurfaceFace()"), qml.index('title: i18n("Enrolled Faces")'))
        self.assertLess(qml.index("header: ColumnLayout"), qml.index("kcm.setSurfaceFace(checked)"))
        self.assertIn("id: previewImage", qml)                             # the frame takes the picture's shape
        self.assertIn("gridUnit * 44", qml)                                 # a large dialog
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
