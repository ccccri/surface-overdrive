#!/usr/bin/env bash
# Rebuild the administrator prompt (polkit-kde-authentication-agent-1) of the exact polkit-kde in the base image, so that it
# fits its content when a message appears or goes (ci/patch_polkit_fit.py).
#
# usage: build_polkit_agent.sh <polkit-kde version-release, e.g. 6.8.4-1.fc45> <out dir>
#
# The dialog's QML is compiled into the program, so the change is made in the source tree (Fedora's SRPM of that version with
# Fedora's own patches, ours on top). When the patch does not fit, nothing is built and the image keeps Fedora's program.
set -euo pipefail

nvr=${1:?usage: build_polkit_agent.sh <version-release> <out dir>}
out=${2:?}
here=$(cd "$(dirname "$0")" && pwd)
ver=${nvr%%-*}
rel=${nvr#*-}
top=/build-pk
rm -rf "$top"
mkdir -p "$top"/{SOURCES,SPECS,BUILD,RPMS,SRPMS} "$out"

dnf -y install --setopt=install_weak_deps=False rpm-build dnf-plugins-core curl python3 cmake ninja-build >/dev/null
curl -fsSL --retry 4 -o /tmp/pk.src.rpm "https://kojipkgs.fedoraproject.org/packages/polkit-kde/$ver/$rel/src/polkit-kde-$ver-$rel.src.rpm"
rpm --define "_topdir $top" -i /tmp/pk.src.rpm
spec=$top/SPECS/polkit-kde.spec
dnf -y builddep "$spec" >/dev/null
rpmbuild --define "_topdir $top" --nodeps -bp "$spec" >/dev/null
qml=$(find "$top/BUILD" -path '*/qml/QuickAuthDialog.qml' | head -1)
[ -n "$qml" ] || { echo "warning: QuickAuthDialog.qml not found in polkit-kde $nvr, keeping Fedora's prompt"; exit 0; }
src=${qml%/qml/QuickAuthDialog.qml}
python3 "$here/patch_polkit_fit.py" "$src" | tee /tmp/pk.log
grep -q '^patched' /tmp/pk.log || { echo "warning: the administrator prompt keeps its own sizing (Fedora's program is used)"; exit 0; }

cmake -S "$src" -B /build-pk-cmake -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo -DCMAKE_INSTALL_PREFIX=/usr \
    -DKDE_INSTALL_USE_QT_SYS_PATHS=ON -DBUILD_TESTING=OFF >/dev/null
ninja -C /build-pk-cmake polkit-kde-authentication-agent-1
bin=$(find /build-pk-cmake -type f -name 'polkit-kde-authentication-agent-1' -perm -u+x | head -1)
[ -n "$bin" ] || { echo "error: polkit-kde-authentication-agent-1 was not produced" >&2; exit 1; }
strip --strip-debug "$bin"
install -Dm755 "$bin" "$out/usr/libexec/kf6/polkit-kde-authentication-agent-1"
ls -la "$out/usr/libexec/kf6/"
