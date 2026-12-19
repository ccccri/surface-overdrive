import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("patch_pam", Path(__file__).resolve().parent.parent / "ci" / "patch_pam.py")
patch_pam = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patch_pam)

KDE = ("auth        substack      password-auth\n"
       "auth        include       postlogin\n"
       "account     required      pam_nologin.so\n")


class PamPatch(unittest.TestCase):
    def test_goes_before_the_password_once(self):
        once = patch_pam.patch(KDE)
        self.assertLess(once.index("unlock-check\n"), once.index("[success=die default=ignore]"))
        self.assertLess(once.index("unlock-check --was-code"), once.index("substack"))
        self.assertEqual(patch_pam.patch(once), once)

    def test_leaves_an_unknown_layout_alone(self):
        self.assertIsNone(patch_pam.patch("auth include system-auth\n"))
        self.assertIsNone(patch_pam.patch(KDE + KDE))

    def test_a_look_that_found_nobody_stops_before_the_password(self):
        """Gaze's own tool puts its block above the first line that names a password module: ours, after the code."""
        login = patch_pam.patch(KDE, login=True)
        self.assertNotIn("--empty", patch_pam.patch(KDE))
        self.assertEqual(patch_pam.patch(login, login=True), login)
        order = [login.index(x) for x in ("unlock-check\n", "--was-code", "--empty before:pam_unix", "substack")]
        self.assertEqual(order, sorted(order))


if __name__ == "__main__":
    unittest.main()
