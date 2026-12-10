import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "image/rootfs/usr/share/plasma/plasmoids/org.surfaceoverdrive.keyboard"


class OskSwitchTest(unittest.TestCase):
    def test_tray_item_metadata(self):
        meta = json.loads((ROOT / "metadata.json").read_text())
        self.assertEqual(meta["KPlugin"]["Id"], ROOT.name)       # Plasma finds the package by its folder name
        self.assertEqual(meta["X-Plasma-NotificationArea"], "true")
        self.assertTrue(meta["KPlugin"]["EnabledByDefault"])     # a new tray takes it by itself

    def test_tap_toggles_between_never_and_on_tap(self):
        qml = (ROOT / "contents/ui/main.qml").read_text()
        self.assertIn("osk.mode = automatic ? Keyboards.KWinVirtualKeyboard.Never : Keyboards.KWinVirtualKeyboard.NonMouseInput", qml)
        self.assertIn("PlasmaCore.Types.ActiveStatus", qml)      # shown in the tray, not in its overflow


if __name__ == "__main__":
    unittest.main()
