import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("patch_login", Path(__file__).resolve().parent.parent / "ci" / "patch_login.py")
patch_login = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patch_login)

STOCK = {path: "top\n" + "middle\n".join(old for old, _ in changes) + "end\n" for path, changes in patch_login.CHANGES.items()}


class LoginPatch(unittest.TestCase):
    def test_changes_every_file_once(self):
        once = patch_login.patch(STOCK)
        for path, changes in patch_login.CHANGES.items():
            for _, new in changes:
                self.assertEqual(once[path].count(new), 1)
        self.assertEqual(patch_login.patch(once), once)

    def test_changes_nothing_when_one_file_is_unknown(self):
        for path in STOCK:
            self.assertIsNone(patch_login.patch(dict(STOCK, **{path: "another layout\n"})))

    def test_greeter_and_daemon_use_the_same_word(self):
        once = patch_login.patch(STOCK)
        self.assertIn(patch_login.ENDED, once["src/daemon/Display.cpp"])
        self.assertIn(patch_login.ENDED, once["src/frontend/greeter/qml/Main.qml"])


if __name__ == "__main__":
    unittest.main()
