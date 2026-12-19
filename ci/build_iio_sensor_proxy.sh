#!/usr/bin/env bash
# Rebuild Fedora's iio-sensor-proxy reading the accelerometer every 150 ms instead of every 700 ms.
#
# Why: the screen turns when iio-sensor-proxy reports a new orientation, and it looks at the accelerometer only every 700 ms
# (drv-iio-buffer-accel.c and drv-iio-poll-accel.c, g_timeout_add (700, ...)), so a turn started 0-700 ms after the tablet was
# turned (measured 2026-12-18 with monitor-sensor: every event a multiple of 0.70 s after the previous one). The Surface Go's
# sensor hub reports at 10 Hz, so 150 ms reads each new sample at most 50 ms late; the angle thresholds (35 degrees) are unchanged.
#
# usage: build_iio_sensor_proxy.sh <NVR as installed in the base image, e.g. 3.9-3.fc45> <output directory>
# When the sources no longer have the line, nothing is built and the image keeps Fedora's package (warning in the CI log).
set -euo pipefail

nvr=${1:?usage: build_iio_sensor_proxy.sh <version-release> <out dir>}
out=${2:?}
ms=${OVERDRIVE_ACCEL_POLL_MS:-150}
ver=${nvr%%-*}
rel=${nvr#*-}
top=/build-iio
rm -rf "$top"
mkdir -p "$top"/{SOURCES,SPECS,BUILD,RPMS,SRPMS} "$out"

curl -fsSL --retry 4 -o /tmp/iio.src.rpm "https://kojipkgs.fedoraproject.org/packages/iio-sensor-proxy/$ver/$rel/src/iio-sensor-proxy-$ver-$rel.src.rpm"
rpm --define "_topdir $top" -i /tmp/iio.src.rpm
spec=$top/SPECS/iio-sensor-proxy.spec
dnf -y builddep "$spec"

rpmbuild --define "_topdir $top" -bp "$spec" >/dev/null
one=$(find "$top/BUILD" -path '*/src/drv-iio-buffer-accel.c' | head -1)
[ -n "$one" ] || { echo "warning: src/drv-iio-buffer-accel.c not found in iio-sensor-proxy $nvr, keeping Fedora's package"; exit 0; }
src=${one%/src/drv-iio-buffer-accel.c}
for f in drv-iio-buffer-accel.c drv-iio-poll-accel.c; do
    if [ "$(grep -c 'g_timeout_add (700, ' "$src/src/$f")" != 1 ]; then
        echo "warning: iio-sensor-proxy $nvr: src/$f has no single 700 ms read, keeping Fedora's package (turns start up to 0.7 s late)"
        exit 0
    fi
    echo "patched: src/$f reads the accelerometer every $ms ms"
done

# Fedora's spec applies its patches with "git am" and computes its release (%autorelease): the change is one sed after %autosetup,
# and the release is the base one with ".overdrive1" added
python3 - "$spec" "$rel" "$ms" <<'PY'
import re, sys
spec, rel, ms = sys.argv[1], sys.argv[2], sys.argv[3]
s = open(spec).read()
base = re.sub(r"\.fc\d+$", "", rel)
s, n = re.subn(r"^Release:.*$", "Release: %s%%{?dist}.overdrive1" % base, s, count=1, flags=re.M)
assert n == 1, "could not find the Release line"
fix = "sed -i 's/g_timeout_add (700, /g_timeout_add (%s, /' src/drv-iio-buffer-accel.c src/drv-iio-poll-accel.c\n" % ms
s, n = re.subn(r"^(%(?:autosetup|setup).*\n)", lambda m: m.group(1) + fix, s, count=1, flags=re.M)
assert n == 1, "no %autosetup nor %setup in the spec"
open(spec, "w").write(s)
PY

rpmbuild --define "_topdir $top" --nocheck -bb "$spec"
cp "$top"/RPMS/*/iio-sensor-proxy-[0-9]*.rpm "$out"/
ls -la "$out"
