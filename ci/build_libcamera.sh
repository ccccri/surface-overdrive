#!/usr/bin/env bash
# Rebuild Fedora's libcamera package with our patch series applied.
#
# usage: build_libcamera.sh <NVR as installed in the base image, e.g. 0.7.1-1.fc44> <patch directory> <output directory>
#
# The SRPM of exactly that version is fetched from Koji, the patches in <patch directory> are added to the spec in file name order
# (the spec uses %autosetup, so every PatchN line is applied), the release gets a ".overdriveN" suffix so that the rebuilt package
# is newer than Fedora's, and rpmbuild produces the binary packages.
set -euo pipefail

nvr=${1:?usage: build_libcamera.sh <version-release> <patch dir> <out dir>}
patches=${2:?}
out=${3:?}
ver=${nvr%%-*}
rel=${nvr#*-}
top=/build
rm -rf "$top"
mkdir -p "$top"/{SOURCES,SPECS,BUILD,RPMS,SRPMS} "$out"

curl -fsSL -o /tmp/libcamera.src.rpm "https://kojipkgs.fedoraproject.org/packages/libcamera/$ver/$rel/src/libcamera-$ver-$rel.src.rpm"
rpm --define "_topdir $top" -i /tmp/libcamera.src.rpm
spec=$top/SPECS/libcamera.spec

# The series in <patch dir> is written for the oldest libcamera we build; a later libcamera that changed an interface gets the
# adaptations in <patch dir>/since-<version>/ too, for every such version not newer than the one being built (applied after
# the series, in version then file name order).
series=$(ls "$patches"/*.patch | sort)
for dir in $(ls -d "$patches"/since-*/ 2>/dev/null | sort -V); do
    since=$(basename "$dir"); since=${since#since-}
    if [ "$(printf '%s\n%s\n' "$since" "$ver" | sort -V | head -1)" = "$since" ]; then
        series="$series $(ls "$dir"*.patch | sort)"
    fi
done
i=1000
add_lines=""
for p in $series; do
    cp "$p" "$top/SOURCES/"
    add_lines+="Patch$i: $(basename "$p")"$'\n'
    i=$((i + 1))
done
[ -n "$add_lines" ] || { echo "no patches found in $patches" >&2; exit 1; }

# add our patches after Fedora's own, mark the release, and skip the unit tests (they are not packaged)
python3 - "$spec" "$add_lines" <<'EOF'
import re, sys
spec, add = sys.argv[1], sys.argv[2]
s = open(spec).read()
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
open(spec, "w").write(s)
EOF

dnf -y builddep "$spec"
# Not declared in Fedora's spec but needed by meson here (libcamera's backtrace support looks for libdw); Koji's buildroot happens to have it.
dnf -y install --setopt=install_weak_deps=False elfutils-devel
# half of the processors unless told otherwise (see build_kmods.py)
jobs=${OVERDRIVE_JOBS:-$(( ($(nproc) + 1) / 2 ))}
rpmbuild --define "_topdir $top" --define "_smp_build_ncpus $jobs" -bb "$spec"
cp "$top"/RPMS/*/*.rpm "$out"/
ls -la "$out"
