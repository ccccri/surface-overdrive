"""overdrive.face: the switch of face unlock (fake systemctl) and the settings it writes into Gaze's configuration."""
import os
import tempfile
import tomllib
import types
import unittest

from overdrive import face

# the shape Gaze's settings page writes (seen on the tablet, 2026-12-07), shortened
KCM_CONFIG = '''version = 1

[inference]
execution_provider = "cpu"

[security]
level = "medium"
detector = ""
hybrid_policy = ""

[cameras]
rgb = ""
ir = "/dev/video42"
emitter_enabled = false
parallel_capture = "auto"

[auth]
abort_if_ssh = true
require_attention = false

[liveness]
enabled = true
ir_model = false

[storage]
encrypt_templates = true
'''


class Fake:
    def __init__(self, fail=()):
        self.calls, self.fail = [], fail

    def __call__(self, args):
        self.calls.append(tuple(args))
        bad = " ".join(args) in self.fail
        out = {"is-active": "active\n", "is-enabled": "enabled\n"}.get(args[1], "") if args[0] == "systemctl" else ""
        return types.SimpleNamespace(returncode=1 if bad else 0, stdout=out, stderr="boom" if bad else "")


class SwitchTest(unittest.TestCase):
    def test_enable_sets_up_then_runs_every_step(self):
        run, setups = Fake(), []
        admin = []
        face.enable(run, exists=lambda p: True, setup=lambda: setups.append(1), admin=lambda: admin.append(1),
                    admin_back=lambda: [])
        self.assertEqual((setups, admin), ([1], [1]))
        self.assertEqual(run.calls, list(face.ON))

    def test_enable_never_touches_the_bridge(self):
        self.assertEqual({s[1] for s in face.ON if s[0] == face.PAM_TOOL}, {"enable", "enable-login"})
        self.assertNotIn(face.BRIDGE_SERVICE, [a for s in face.ON + face.OFF for a in s])

    def test_admin_failure_takes_everything_back(self):
        run, back = Fake(), []

        def admin():
            raise ValueError("no auth line")
        with self.assertRaisesRegex(RuntimeError, "sudo and polkit"):
            face.enable(run, exists=lambda p: True, setup=lambda: None, admin=admin, admin_back=lambda: back.append(1) or [])
        self.assertEqual(back, [1])
        self.assertEqual(run.calls[-len(face.OFF):], list(face.OFF))

    def test_failure_takes_everything_back(self):
        run = Fake(fail=("/usr/bin/gaze-kde-pam enable --force",))
        with self.assertRaisesRegex(RuntimeError, "boom"):
            face.enable(run, exists=lambda p: True, setup=lambda: None, admin=lambda: None, admin_back=lambda: [])
        self.assertEqual(run.calls[-len(face.OFF):], list(face.OFF))

    def test_bad_configuration_changes_nothing(self):
        run = Fake()

        def setup():
            raise ValueError("no")
        with self.assertRaisesRegex(RuntimeError, "cannot set up"):
            face.enable(run, exists=lambda p: True, setup=setup)
        self.assertEqual(run.calls, [])

    def test_disable_tries_every_step(self):
        run = Fake(fail=("/usr/bin/gaze-kde-pam disable-login",))
        self.assertEqual(face.disable(run, admin=lambda: ["x"]), ["x", "/usr/bin/gaze-kde-pam disable-login"])
        self.assertEqual(run.calls, list(face.OFF))

    def test_no_gaze_no_change(self):
        run = Fake()
        with self.assertRaises(RuntimeError):
            face.enable(run, exists=lambda p: False, setup=lambda: None)
        self.assertEqual(run.calls, [])

    def test_refresh(self):
        run, setups = Fake(), []
        self.assertEqual(face.refresh(run, exists=lambda p: False, current=lambda: True, setup=lambda: setups.append(1)), [])
        self.assertEqual((run.calls, setups), ([], []))
        admin = []
        face.refresh(run, exists=lambda p: p == face.LOGIN_FLAG, current=lambda: False, setup=lambda: setups.append(1),
                     admin=lambda: admin.append(1), drop=lambda: run.calls.append("drop"))
        self.assertEqual((setups, admin), ([1], [1]))
        self.assertEqual(run.calls, [(face.PAM_TOOL, "disable-login"), "drop", (face.PAM_TOOL, "enable-login")])

    def test_stale_login_copy_goes_and_a_foreign_one_stays(self):
        with tempfile.TemporaryDirectory() as etc, tempfile.TemporaryDirectory() as usr:
            mine, vendor = os.path.join(etc, "plasmalogin"), os.path.join(usr, "plasmalogin")

            def put(path, text):
                with open(path, "w") as f:
                    f.write(text)
            put(mine, "auth x %s\n" % face.UNLOCK_CHECK)
            face.drop_login_copy(etc, usr)
            self.assertTrue(os.path.exists(mine))           # nothing to copy from: the only stack stays
            put(vendor, "auth x %s\nauth y\n" % face.UNLOCK_CHECK)
            face.drop_login_copy(etc, usr)
            self.assertFalse(os.path.exists(mine))
            face.drop_login_copy(etc, usr)                  # no copy: no error
            put(mine, "auth somebody else's\n")
            face.drop_login_copy(etc, usr)
            self.assertTrue(os.path.exists(mine))

    def test_status(self):
        self.assertEqual(face.status(Fake(), exists=lambda p: True, bridge=lambda: {"led": "on"}),
                         {"installed": True, "bridge": True, "daemon": True, "enabled": True, "led": "on"})


SUDO = """#%PAM-1.0
auth       include      system-auth
account    include      system-auth
"""


class AdminStackTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.etc, self.usr = os.path.join(self.dir, "etc"), os.path.join(self.dir, "usr")
        os.makedirs(self.etc)
        os.makedirs(self.usr)
        self.copied = os.path.join(self.dir, "copied-%s")
        with open(os.path.join(self.etc, "sudo"), "w") as f:
            f.write(SUDO)
        with open(os.path.join(self.usr, "polkit-1"), "w") as f:
            f.write("#%PAM-1.0\n\nauth       include      system-auth\n")

    def read(self, *p):
        with open(os.path.join(self.dir, *p)) as f:
            return f.read()

    def test_block_before_first_auth_once(self):
        text = face.with_admin_block(face.with_admin_block(SUDO))
        self.assertEqual(text.count("pam_gaze.so"), 1)
        self.assertLess(text.index("pam_faillock.so"), text.index("pam_gaze.so"))
        self.assertLess(text.index("over-ssh"), text.index("pam_gaze.so"))      # skipped over ssh
        self.assertLess(text.index("pam_gaze.so"), text.index("auth       include"))
        self.assertEqual(face.without_admin_block(text), SUDO)
        with self.assertRaises(ValueError):
            face.with_admin_block("#%PAM-1.0\naccount include x\n")

    def test_on_then_off_leaves_nothing(self):
        face.admin_on(self.etc, self.usr, self.copied)
        self.assertIn("pam_gaze.so", self.read("etc", "sudo"))
        self.assertIn("pam_gaze.so", self.read("etc", "polkit-1"))
        self.assertTrue(os.path.exists(self.copied % "polkit-1"))
        face.admin_on(self.etc, self.usr, self.copied)          # again (each start of gazed): still one block
        self.assertEqual(self.read("etc", "polkit-1").count("pam_gaze.so"), 1)
        self.assertEqual(face.admin_off(self.etc, self.copied), [])
        self.assertEqual(self.read("etc", "sudo"), SUDO)
        self.assertFalse(os.path.exists(os.path.join(self.etc, "polkit-1")))
        self.assertFalse(os.path.exists(self.copied % "polkit-1"))


class SettingsTest(unittest.TestCase):
    def test_kcm_file(self):
        out = face.set_toml(KCM_CONFIG, face.SETTINGS)
        parsed = tomllib.loads(out)
        self.assertEqual(parsed["cameras"]["rgb"], "")                      # infrared only (D-033)
        self.assertEqual(parsed["security"]["level"], "custom")
        self.assertEqual(parsed["security"]["hybrid_policy"], "fallback_on_dark")   # the infrared camera alone in the dark
        self.assertEqual((parsed["security"]["detector"], parsed["security"]["recognizer"]), ("standard", "standard"))
        self.assertEqual(parsed["security"]["rgb_threshold"], 0.5)
        self.assertEqual(parsed["security"]["ir_threshold"], 0.5)
        self.assertTrue(parsed["liveness"]["ir_model"])
        self.assertEqual(parsed["auth"]["abort_if_ssh"], True)
        self.assertEqual(parsed["version"], 1)
        self.assertEqual(out.count("[cameras]"), 1)
        self.assertEqual(face.set_toml(out, face.SETTINGS), out)

    def test_packaged_file_comments_and_arrays(self):
        text = ('[cameras]\n# rgb = ["usb:046d:081b", "primary"]\nrgb = [\n  "usb:1:2",\n  "primary",\n]\n'
                'dark_luma_threshold = 20\n\n[[cameras.fallback]]\nrgb = "usb:045e:0991"\n')
        parsed = tomllib.loads(face.set_toml(text, face.SETTINGS))
        self.assertEqual(parsed["cameras"]["rgb"], "")
        self.assertEqual(parsed["cameras"]["dark_luma_threshold"], 20)
        self.assertEqual(parsed["cameras"]["fallback"][0]["rgb"], "usb:045e:0991")
        self.assertEqual(parsed["storage"]["encrypt_templates"], True)  # a missing section is added

    def test_unreadable_result_raises(self):
        with self.assertRaises(ValueError):
            face.set_toml("[cameras\n", face.SETTINGS)

    def test_configure_writes_file_and_stamp(self):
        with tempfile.TemporaryDirectory() as d:
            path, stamp = os.path.join(d, "config.toml"), os.path.join(d, "stamp")
            with open(path, "w") as f:
                f.write(KCM_CONFIG)
            self.assertFalse(face.settings_current(stamp))
            face.configure(path, stamp)
            self.assertTrue(face.settings_current(stamp))
            self.assertEqual(oct(os.stat(path).st_mode & 0o777), "0o644")
            with open(path, "rb") as f:
                self.assertEqual(tomllib.load(f)["cameras"]["parallel_capture"], "never")


if __name__ == "__main__":
    unittest.main()
