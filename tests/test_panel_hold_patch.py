import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("patch_panel_hold", Path(__file__).resolve().parent.parent / "ci" / "patch_panel_hold.py")
patch_panel_hold = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patch_panel_hold)

STOCK = "    TapHandler {\n        acceptedButtons: Qt.LeftButton\n" + patch_panel_hold.ANCHOR + "    }\n"


class PanelHoldPatch(unittest.TestCase):
    def test_long_press_as_long_as_the_desktop(self):
        once = patch_panel_hold.patch(STOCK)
        self.assertIn("longPressThreshold: %d " % patch_panel_hold.HOLD_S, once)
        self.assertEqual(patch_panel_hold.patch(once), once)

    def test_same_time_as_the_desktop(self):
        spec2 = importlib.util.spec_from_file_location("patch_desktop_hold", Path(__file__).resolve().parent.parent / "ci" / "patch_desktop_hold.py")
        desktop = importlib.util.module_from_spec(spec2)
        spec2.loader.exec_module(desktop)
        self.assertEqual(patch_panel_hold.HOLD_S * 1000, desktop.HOLD_MS)

    def test_unknown_layout_left_alone(self):
        self.assertIsNone(patch_panel_hold.patch("Item {}\n"))


if __name__ == "__main__":
    unittest.main()
