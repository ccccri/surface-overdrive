"""ci/patch_gaze.py: the AVX2 gate of Gaze."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("patch_gaze", Path(__file__).resolve().parents[1] / "ci" / "patch_gaze.py")
patch_gaze = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patch_gaze)

CPU = '    {\n        std::arch::is_x86_feature_detected!("avx2")\n    }\n'


class GazePatchTest(unittest.TestCase):
    def test_source_once_and_again(self):
        once = patch_gaze.patch_source(CPU)
        self.assertIn('|| std::env::var_os("GAZE_CPU_ORT_PATH").is_some()', once)
        self.assertIn('std::path::Path::new("/usr/lib/systemd/system/gazed.service.d/50-surface-overdrive.conf")', once)
        self.assertEqual(patch_gaze.patch_source(once), once)

    def test_source_changed_upstream_stops(self):
        with self.assertRaises(ValueError):
            patch_gaze.patch_source("fn supports_inference() -> bool { true }\n")


    def test_dropin_exists(self):
        self.assertTrue((Path(__file__).resolve().parents[1] / "image/rootfs" / patch_gaze.DROPIN.lstrip("/")).is_file())


class RepositoryKeyTest(unittest.TestCase):
    def test_only_a_public_key(self):
        """The file is excluded from the secret scan (team/handoff.json): it must stay a public key."""
        text = (Path(__file__).resolve().parents[1] / "ci" / "gundulabs-repo.asc").read_text()
        self.assertIn("BEGIN PGP PUBLIC KEY BLOCK", text)
        self.assertNotIn("PRIVATE", text)


if __name__ == "__main__":
    unittest.main()
