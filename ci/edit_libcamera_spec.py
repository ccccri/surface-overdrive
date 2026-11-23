#!/usr/bin/env python3
"""Edit Fedora's libcamera.spec for our rebuilt package.

Kept out of ci/build_libcamera.sh so the spec edit can be tested with synthetic spec texts: a full Fedora build is too slow
for a unit test, and a Fedora base update has broken this edit before.

usage: edit_libcamera_spec.py <spec> <added-patch-lines>
"""
import re
import sys


def edit_spec(text, add):
    s = text
    # after Fedora's last PatchN line (whatever its number: Fedora 45 dropped Patch01 and kept Patch02), or after the last SourceN
    # line when Fedora carries no patch at all; ours are numbered from 1000, so they apply after Fedora's
    lines = s.splitlines(keepends=True)
    for pattern in (r"Patch\d+\s*:", r"Source\d+\s*:"):
        hits = [i for i, l in enumerate(lines) if re.match(pattern, l)]
        if hits:
            lines.insert(hits[-1] + 1, add)
            break
    else:
        raise AssertionError("could not find a Patch or Source line in the spec")
    s = "".join(lines)
    s, n = re.subn(r"^(Release:\s*\S+?)(%\{\?dist\})", r"\1\2.overdrive1", s, count=1, flags=re.M)
    assert n == 1, "could not find the Release line"
    s = s.replace("-Dtest=true", "-Dtest=false")
    # Fedora re-signs the IPA modules after stripping, but at %{_libdir}/libcamera/ipa_*.so, where libcamera 0.7 no longer puts
    # them (they are in .../libcamera/ipa/): the stripped modules kept the signatures of the unstripped ones, libcamera took them
    # for untrusted and ran them isolated, in a process of their own at normal priority. Starved by a busy processor (an app
    # drawing the preview, a second one using the camera), the IPA fell behind and the camera stalled after a few frames.
    # Signed for real, the IPA runs inside the camera service, at its priority and without the IPC (2026-11-06).
    s = s.replace("%{buildroot}/%{_libdir}/libcamera/ipa_*.so",
                  "$(ls %{buildroot}/%{_libdir}/libcamera/ipa_*.so %{buildroot}/%{_libdir}/libcamera/ipa/ipa_*.so 2>/dev/null)")
    return s


def main():
    spec, add = sys.argv[1], sys.argv[2]
    with open(spec) as f:
        s = f.read()
    with open(spec, "w") as f:
        f.write(edit_spec(s, add))


if __name__ == "__main__":
    main()
