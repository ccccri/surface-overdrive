import configparser
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TouchDragDistance(unittest.TestCase):
    def test_taps_survive_a_moving_finger(self):
        cfg = configparser.ConfigParser(comment_prefixes=("#",), strict=False)
        cfg.optionxform = str
        cfg.read(ROOT / "image/rootfs/etc/xdg/kdeglobals")
        self.assertGreaterEqual(int(cfg["KDE"]["StartDragDist"]), 16)


if __name__ == "__main__":
    unittest.main()
