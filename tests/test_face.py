"""overdrive.face: the switch of face unlock, with a fake systemctl."""
import types
import unittest

from overdrive import face


class Fake:
    def __init__(self, fail=()):
        self.calls, self.fail = [], fail

    def __call__(self, args):
        self.calls.append(tuple(args))
        bad = " ".join(args) in self.fail
        out = {"is-active": "active\n", "is-enabled": "enabled\n"}.get(args[1], "") if args[0] == "systemctl" else ""
        return types.SimpleNamespace(returncode=1 if bad else 0, stdout=out, stderr="boom" if bad else "")


class FaceTest(unittest.TestCase):
    def test_enable_runs_every_step(self):
        run = Fake()
        face.enable(run, exists=lambda p: True)
        self.assertEqual(run.calls, list(face.ON))

    def test_enable_never_touches_sudo_or_polkit_pam(self):
        self.assertEqual({s[1] for s in face.ON if s[0] == face.PAM_TOOL}, {"enable", "enable-login"})

    def test_failure_takes_everything_back(self):
        run = Fake(fail=("/usr/bin/gaze-kde-pam enable --force",))
        with self.assertRaisesRegex(RuntimeError, "boom"):
            face.enable(run, exists=lambda p: True)
        self.assertEqual(run.calls[-len(face.OFF):], list(face.OFF))

    def test_disable_tries_every_step(self):
        run = Fake(fail=("/usr/bin/gaze-kde-pam disable-login",))
        self.assertEqual(face.disable(run), ["/usr/bin/gaze-kde-pam disable-login"])
        self.assertEqual(run.calls, list(face.OFF))

    def test_no_gaze_no_change(self):
        run = Fake()
        with self.assertRaises(RuntimeError):
            face.enable(run, exists=lambda p: False)
        self.assertEqual(run.calls, [])

    def test_refresh_remakes_the_login_copy_only_when_login_is_on(self):
        run = Fake()
        self.assertEqual(face.refresh(run, exists=lambda p: False), [])
        self.assertEqual(run.calls, [])
        self.assertEqual(face.refresh(run, exists=lambda p: p == face.LOGIN_FLAG), [])
        self.assertEqual(run.calls, [(face.PAM_TOOL, "disable-login"), (face.PAM_TOOL, "enable-login")])

    def test_status(self):
        self.assertEqual(face.status(Fake(), exists=lambda p: True),
                         {"installed": True, "bridge": True, "daemon": True, "enabled": True})


if __name__ == "__main__":
    unittest.main()
