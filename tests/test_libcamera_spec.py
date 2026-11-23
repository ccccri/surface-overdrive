"""The edit of Fedora's libcamera.spec made by the image build (ci/edit_libcamera_spec.py)."""
import importlib.util
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
spec = importlib.util.spec_from_file_location("edit_libcamera_spec", str(ROOT / "ci" / "edit_libcamera_spec.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

ADD = "Patch1000: 0001-overdrive.patch\nPatch1001: 0002-overdrive.patch\n"
IPA = "%{buildroot}/%{_libdir}/libcamera/ipa_*.so"


def make_spec(patches=(2,), sources=(0,), release="Release:        6.fc45%{?dist}"):
    lines = ["Name:           libcamera\n", "Version:        0.7.2\n", release + "\n"]
    lines += [f"Source{n}:       source-{n}.tar.gz\n" for n in sources]
    lines += [f"Patch{n:02d}:       fedora-{n:02d}.patch\n" for n in patches]
    lines += ["\n%description\nThe camera stack.\n",
              "\n%build\n%meson -Dtest=true -Dpipewire=enabled\n",
              f"\n%install\nchmod 0644 {IPA}\n"]
    return "".join(lines)


class LibcameraSpec(unittest.TestCase):
    def test_patch02_only(self):
        """Fedora 45 dropped Patch01: our patches must follow the last remaining one."""
        out = mod.edit_spec(make_spec(patches=(2,)), ADD)
        self.assertIn("Patch02:       fedora-02.patch\n" + ADD + "\n%description", out)
        self.assertEqual(out.count(ADD), 1)

    def test_patch01_and_patch02(self):
        out = mod.edit_spec(make_spec(patches=(1, 2)), ADD)
        self.assertIn("Patch02:       fedora-02.patch\n" + ADD, out)
        self.assertNotIn("Patch01:       fedora-01.patch\n" + ADD, out)
        self.assertEqual(out.count(ADD), 1)

    def test_sources_but_no_patches(self):
        out = mod.edit_spec(make_spec(patches=(), sources=(0, 1, 2, 3)), ADD)
        self.assertIn("Source3:       source-3.tar.gz\n" + ADD, out)
        self.assertEqual(out.count(ADD), 1)

    def test_release_with_dist_macro(self):
        for release in ("Release:        6.fc45%{?dist}", "Release: 1%{?dist}"):
            out = mod.edit_spec(make_spec(release=release), ADD)
            self.assertIn(release + ".overdrive1\n", out)

    def test_release_without_dist_macro(self):
        """The spec edit has always needed %{?dist} to place the suffix; keep that behaviour."""
        with self.assertRaisesRegex(AssertionError, "could not find the Release line"):
            mod.edit_spec(make_spec(release="Release:        6.fc45"), ADD)

    def test_test_flag_and_ipa_signing(self):
        out = mod.edit_spec(make_spec(), ADD)
        self.assertIn("%meson -Dtest=false -Dpipewire=enabled", out)
        self.assertNotIn("-Dtest=true", out)
        self.assertIn("$(ls " + IPA + " "
                      "%{buildroot}/%{_libdir}/libcamera/ipa/ipa_*.so 2>/dev/null)", out)

    def test_no_patch_and_no_source(self):
        with self.assertRaisesRegex(AssertionError, "could not find a Patch or Source line"):
            mod.edit_spec(make_spec(patches=(), sources=()), ADD)

    def test_build_uses_and_copies_the_helper(self):
        script = (ROOT / "ci" / "build_libcamera.sh").read_text()
        container = (ROOT / "Containerfile").read_text()
        self.assertIn("edit_libcamera_spec.py", script)
        self.assertIn("COPY ci/build_libcamera.sh ci/edit_libcamera_spec.py /src/ci/", container)


if __name__ == "__main__":
    unittest.main()
