import getpass
import json
import os
import tempfile
import unittest

from overdrive import unlock

USER = getpass.getuser()


# Which count check() writes depends on who runs it: the lock screen as the user ("tries"), the login screen as root
# ("tries-login"). The tests follow the side they run on, so they mean the same as a user on the PC and as root in a
# cloud container.
def _own_count():
    return unlock._own_count()


def _other_count():
    (other,) = [name for name in unlock.COUNTS if name != unlock._own_count()]
    return other


class UnlockTest(unittest.TestCase):
    def setUp(self):
        self.store = os.path.join(tempfile.mkdtemp(), "unlock")

    def test_valid_codes(self):
        self.assertTrue(unlock.valid("pin", "1234"))
        self.assertTrue(unlock.valid("pin", "123456789012"))
        self.assertFalse(unlock.valid("pin", "123"))
        self.assertFalse(unlock.valid("pin", "1234567890123"))
        self.assertFalse(unlock.valid("pin", "12a4"))
        self.assertFalse(unlock.valid("pin", "١٢٣٤"))          # digits of another script are not on the keypad
        self.assertTrue(unlock.valid("pattern", "1235"))
        self.assertFalse(unlock.valid("pattern", "1231"))      # a dot at most once
        self.assertFalse(unlock.valid("pattern", "1230"))
        self.assertFalse(unlock.valid("pattern", "123"))
        self.assertFalse(unlock.valid("other", "1234"))

    def test_no_code_means_no_answer(self):
        self.assertIsNone(unlock.check(USER, "1234", self.store))
        self.assertEqual(unlock.status(USER, self.store), {"kind": "", "blocked": False, "length": 0})

    def test_set_check_and_clear(self):
        self.assertEqual(unlock.set_code(USER, "pin", "2580", self.store), {"kind": "pin", "blocked": False, "length": 4})
        self.assertEqual(unlock.set_code(USER, "pin", "258000", self.store)["length"], 6)
        self.assertEqual(unlock.set_code(USER, "pin", "2580", self.store)["length"], 4)
        self.assertTrue(unlock.check(USER, "2580", self.store))
        self.assertFalse(unlock.check(USER, "2581", self.store))
        secret = open(os.path.join(self.store, USER, "secret")).read()
        self.assertNotIn("2580", secret)
        self.assertEqual(os.stat(os.path.join(self.store, USER, "secret")).st_mode & 0o777, 0o640)
        unlock.set_code(USER, "pattern", "14789", self.store)
        self.assertEqual(unlock.status(USER, self.store)["kind"], "pattern")
        self.assertFalse(os.path.exists(os.path.join(self.store, USER, "pin.svg")))
        self.assertEqual(unlock.status(USER, self.store)["length"], 0)
        self.assertEqual([n for n in os.listdir(os.path.join(self.store, USER)) if n.startswith("pin-length")], [])
        self.assertFalse(unlock.check(USER, "2580", self.store))
        self.assertTrue(unlock.check(USER, "14789", self.store))
        unlock.clear(USER, self.store)
        self.assertIsNone(unlock.check(USER, "14789", self.store))

    def test_bad_codes_are_refused(self):
        for kind, code in (("pin", "12"), ("pattern", "1123"), ("face", "1234")):
            with self.assertRaises(ValueError):
                unlock.set_code(USER, kind, code, self.store)
        with self.assertRaises(ValueError):
            unlock.status("../etc", self.store)

    def test_wrong_tries_block_until_passed(self):
        unlock.set_code(USER, "pin", "2580", self.store)
        for _ in range(unlock.MAX_TRIES):
            self.assertFalse(unlock.check(USER, "0000", self.store))
        self.assertTrue(unlock.status(USER, self.store)["blocked"])
        self.assertFalse(unlock.check(USER, "2580", self.store))          # blocked: even the right code waits for the password
        unlock.passed(USER, self.store)
        self.assertTrue(unlock.check(USER, "2580", self.store))

    def test_a_password_is_not_a_try(self):
        unlock.set_code(USER, "pin", "2580", self.store)
        for _ in range(unlock.MAX_TRIES + 2):
            self.assertFalse(unlock.check(USER, "correct horse", self.store))
            self.assertFalse(unlock.check(USER, "9" * 100, self.store))
        self.assertFalse(unlock.status(USER, self.store)["blocked"])
        self.assertTrue(unlock.check(USER, "2580", self.store))

    def test_was_code_tells_a_wrong_code_from_a_password(self):
        self.assertFalse(unlock.was_code(USER, "0000", self.store))          # no code set: everything is a password
        unlock.set_code(USER, "pin", "2580", self.store)
        self.assertTrue(unlock.was_code(USER, "0000", self.store))
        self.assertFalse(unlock.was_code(USER, "correct horse", self.store))
        self.assertFalse(unlock.was_code(USER, "9" * 100, self.store))
        unlock.set_code(USER, "pattern", "1235", self.store)
        self.assertTrue(unlock.was_code(USER, "7415", self.store))
        self.assertFalse(unlock.was_code(USER, "1123", self.store))          # a dot twice: not a pattern

    def test_right_code_forgets_wrong_tries(self):
        unlock.set_code(USER, "pin", "2580", self.store)
        for _ in range(unlock.MAX_TRIES - 1):
            unlock.check(USER, "0000", self.store)
        self.assertTrue(unlock.check(USER, "2580", self.store))
        self.assertFalse(unlock.check(USER, "0000", self.store))
        self.assertFalse(unlock.status(USER, self.store)["blocked"])

    def test_damaged_secret_is_no_code(self):
        unlock.set_code(USER, "pin", "2580", self.store)
        with open(os.path.join(self.store, USER, "secret"), "w") as f:
            json.dump({"kind": "pin"}, f)
        self.assertIsNone(unlock.check(USER, "2580", self.store))


    def test_count_kept_in_place(self):
        unlock.set_code(USER, "pin", "2580", self.store)
        count = os.path.join(self.store, USER, "state", _own_count())
        unlock.check(USER, "0000", self.store)
        inode = os.stat(count).st_ino
        unlock.check(USER, "0001", self.store)
        self.assertEqual(open(count).read().strip(), "2")
        self.assertEqual(os.stat(count).st_ino, inode)                           # written over, not replaced
        self.assertTrue(unlock.check(USER, "2580", self.store))
        self.assertFalse(os.path.exists(count))

    def test_block_counts_both_screens(self):
        unlock.set_code(USER, "pin", "2580", self.store)
        state = os.path.join(self.store, USER, "state")
        with open(os.path.join(state, _other_count()), "w") as f:
            f.write("%d\n" % (unlock.MAX_TRIES - 1))                             # wrong codes on the other screen
        self.assertFalse(unlock.check(USER, "0000", self.store))                 # one more on this one
        self.assertTrue(unlock.status(USER, self.store)["blocked"])

    def test_right_code_wins_over_a_broken_count(self):
        unlock.set_code(USER, "pin", "2580", self.store)
        state = os.path.join(self.store, USER, "state")
        os.mkdir(os.path.join(state, _own_count()))                              # cannot be written as a file
        self.assertTrue(unlock.check(USER, "2580", self.store))


if __name__ == "__main__":
    unittest.main()
