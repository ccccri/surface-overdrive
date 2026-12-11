import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "image/rootfs/usr/share/kwin/scripts/overdrive_prompt_keyboard/contents/code/main.js"


class PromptFitTest(unittest.TestCase):
    """The administrator prompt is resized by KWin to its own limits while it is open (it cannot grow by itself)."""

    def test_fits_while_open(self):
        js = SCRIPT.read_text()
        self.assertIn("function fit(w)", js)
        self.assertIn("min.height - client.height", js)
        self.assertIn("w.closed.connect(() => fitter.stop())", js)

    def test_no_size_rule(self):
        rules = (ROOT / "image/rootfs/etc/xdg/kwinrulesrc").read_text()
        self.assertNotIn("[surface-overdrive-polkit]", rules)
        self.assertNotIn("polkit", (ROOT / "Containerfile").read_text().split("COPY --from=taskmanager")[0].split("AS probe")[1])


if __name__ == "__main__":
    unittest.main()
