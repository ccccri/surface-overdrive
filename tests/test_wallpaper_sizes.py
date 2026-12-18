import os
import subprocess
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "ci", "wallpaper_sizes.sh")


class WallpaperLinks(unittest.TestCase):
    """Every size of the default wallpaper ends at a screen-sized JPEG: the lock screen decoded the 4096x4096 JPEG XL for 5.3 s
    after a turn back to landscape (2026-12-18)."""

    def make(self, root, dark_copies=True):
        night = os.path.join(root, "usr/share/backgrounds/night.jxl")
        os.makedirs(os.path.dirname(night))
        open(night, "w").close()
        pkg = os.path.join(root, "usr/share/wallpapers/F45/contents")
        for d in ("images", "images_dark"):
            os.makedirs(os.path.join(pkg, d))
            for n in ("1920x1080", "1080x1920", "1800x1200", "5120x2880"):
                os.symlink(night, os.path.join(pkg, d, n + ".jxl"))
            if d == "images" or dark_copies:
                for n in ("1800x1200", "1200x1800"):
                    open(os.path.join(pkg, d, n + ".jpg"), "w").close()
        os.symlink("F45", os.path.join(root, "usr/share/wallpapers/Default"))
        return pkg

    def run_link(self, root):
        return subprocess.run(["bash", SCRIPT, "link", root], capture_output=True, text=True, check=True).stdout

    def test_every_size_links_to_the_copy_of_its_orientation(self):
        with tempfile.TemporaryDirectory() as root:
            pkg = self.make(root)
            self.run_link(root)
            names = sorted(os.listdir(os.path.join(pkg, "images")))
            self.assertEqual(names, ["1080x1920.jpg", "1200x1800.jpg", "1800x1200.jpg", "1920x1080.jpg", "5120x2880.jpg"])
            self.assertEqual(os.readlink(os.path.join(pkg, "images", "1920x1080.jpg")), "1800x1200.jpg")
            self.assertEqual(os.readlink(os.path.join(pkg, "images_dark", "1080x1920.jpg")), "1200x1800.jpg")
            self.assertFalse(os.path.islink(os.path.join(pkg, "images", "1800x1200.jpg")))
            # a second run changes nothing
            self.run_link(root)
            self.assertEqual(sorted(os.listdir(os.path.join(pkg, "images"))), names)

    def test_a_variant_without_copies_is_left_alone(self):
        with tempfile.TemporaryDirectory() as root:
            pkg = self.make(root, dark_copies=False)
            out = self.run_link(root)
            self.assertIn("skipped: no screen-sized copies", out)
            self.assertIn("1920x1080.jxl", os.listdir(os.path.join(pkg, "images_dark")))


if __name__ == "__main__":
    unittest.main()
