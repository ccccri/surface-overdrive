"""overdrivectl loads only the modules a command uses (the settings pages call some commands every few seconds)."""
import os
import subprocess
import sys
import unittest

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
PROBE = """
import sys
from overdrive import ctl
try:
    ctl.main(sys.argv[1:])
except SystemExit:
    pass
except Exception:
    pass
print(sorted(m for m in sys.modules if m.startswith("overdrive.")))
"""


def loaded(*argv):
    out = subprocess.run([sys.executable, "-c", PROBE, *argv], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=SRC),
                         timeout=60).stdout
    return eval(out.strip().splitlines()[-1])


class LazyImports(unittest.TestCase):
    def test_import_alone_loads_no_submodule(self):
        self.assertEqual(loaded("--help"), ["overdrive.ctl"])

    def test_heavy_modules_stay_out_of_the_polled_commands(self):
        mods = loaded("pen")
        for heavy in ("overdrive.maintenance", "overdrive.unlock", "overdrive.health", "overdrive.camera", "overdrive.audio.eq"):
            self.assertNotIn(heavy, mods)

    def test_attribute_access_reaches_the_module(self):
        sys.path.insert(0, SRC)
        from overdrive import ctl
        from overdrive import health
        self.assertIs(ctl.health.run_all, health.run_all)


if __name__ == "__main__":
    unittest.main()
