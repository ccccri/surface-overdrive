import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("patch_polkit_fit", ROOT / "ci" / "patch_polkit_fit.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

ORIGINAL = """    readonly property real intendedWindowHeight: column.implicitHeight
""" + mod.ANCHOR


class PolkitFitTest(unittest.TestCase):
    def test_grows_with_maximum_first(self):
        out = mod.patch(ORIGINAL)
        self.assertIsNotNone(out)
        grow = out.index("if (intendedWindowHeight > maximumHeight)")
        self.assertLess(out.index("maximumHeight = intendedWindowHeight", grow), out.index("minimumHeight = intendedWindowHeight", grow))
        self.assertEqual(mod.patch(out), out)

    def test_other_layout_left_alone(self):
        self.assertIsNone(mod.patch("Window {}\n"))

    def test_built_into_image(self):
        text = (ROOT / "Containerfile").read_text()
        self.assertIn("build_polkit_agent.sh", text)
        self.assertIn("COPY --from=polkitagent /out/usr/ /usr/", text)

    def test_no_size_rule_left(self):
        rules = (ROOT / "image/rootfs/etc/xdg/kwinrulesrc").read_text()
        self.assertNotIn("[surface-overdrive-polkit]", rules)


if __name__ == "__main__":
    unittest.main()
