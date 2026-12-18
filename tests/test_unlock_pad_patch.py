import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("patch_unlock_pad", Path(__file__).resolve().parent.parent / "ci" / "patch_unlock_pad.py")
patch_unlock_pad = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patch_unlock_pad)


def stock(target):
    return "SessionManagementScreen {\n" + "".join((c[0] if isinstance(c, list) else c)[0] for c in patch_unlock_pad.TARGETS[target]["changes"]) + "}\n"


class UnlockPadPatch(unittest.TestCase):
    def test_lock_screen(self):
        once = patch_unlock_pad.patch(stock("lockscreen"), "lockscreen")
        self.assertIn("UnlockPad.qml", once)
        self.assertIn("visible: !overdrivePad.padActive", once)
        self.assertIn("function onFailed(kind)", once)
        self.assertIn("Authenticator.Fingerprint\n        visible: false", once)
        self.assertIn("h += natural(c) + inner.spacing", once)       # messages count as a fixed height
        self.assertIn("h += natural(c); n++", once)
        # the size follows the geometry of the screen only, a moment after it settles: no binding to the messages
        self.assertNotIn("item.room = Qt.binding", once)
        self.assertIn("onGeometryChanged: roomSettle.restart()", once)
        self.assertIn("if (room !== null) overdrivePad.item.room = room", once)
        self.assertIn("!prompts.visible ? null", once)     # never sized while hidden
        self.assertIn("if (c instanceof Loader) return c.item && c.item.visible", once)   # hidden media controls take no room
        self.assertEqual(patch_unlock_pad.patch(once, "lockscreen"), once)

    def test_login_screen(self):
        once = patch_unlock_pad.patch(stock("login"), "login")
        self.assertIn("root.userList.selectedUser", once)
        self.assertIn("function onLoginFailed()", once)
        self.assertLess(once.index("overdrivePad"), once.index("// Synchronise state"))

    def test_lock_screen_footer(self):
        footer = "Item {\n" + "".join(c[0][0] for c in patch_unlock_pad.TARGETS["lockscreen-footer"]["changes"]) + "}\n"
        once = patch_unlock_pad.patch("// Surface Overdrive: other change\n" + footer, "lockscreen-footer")
        self.assertIn("!mainBlock.overdrivePadActive", once)
        self.assertEqual(patch_unlock_pad.patch(once, "lockscreen-footer"), once)

    def test_leaves_an_unknown_layout_alone(self):
        self.assertIsNone(patch_unlock_pad.patch("SessionManagementScreen { }\n", "lockscreen"))
        self.assertIsNone(patch_unlock_pad.patch("SessionManagementScreen { }\n", "login"))


if __name__ == "__main__":
    unittest.main()
