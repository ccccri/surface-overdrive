#!/bin/bash
# The newest Gaze of its repository: rebuild its daemon and its command line from the same version's source with our patch
# (ci/patch_gaze.py). Writes <out>/bin/{gazed,gaze,version}, and <out>/kde-src: the source of Gaze's System Settings page with
# the switch of face unlock (built against Plasma by the gazekcm stage of the Containerfile). Anything that does not fit stops the image build (D-029).
set -euo pipefail
out=$1
here=$(dirname "$(readlink -f "$0")")

cp "$here/gundulabs-repo.asc" /etc/pki/rpm-gpg/RPM-GPG-KEY-gundulabs
cp "$here/gundulabs.repo" /etc/yum.repos.d/
version=$(dnf5 -y -q repoquery --repo=gundulabs --latest-limit=1 --queryformat '%{version}' gaze)
[ -n "$version" ] || { echo "error: no gaze in its repository for this Fedora" >&2; exit 1; }
echo "gaze $version"

dnf5 -y install --setopt=install_weak_deps=False cargo rust gcc gcc-c++ clang clang-devel opencv-devel libv4l-devel \
    pam-devel pkgconf-pkg-config tpm2-tss-devel gstreamer1-devel gstreamer1-plugins-base-devel openssl-devel curl tar gzip python3 patch
mkdir -p /build/gaze "$out/bin" "$out/kde-src/integrations/kde" "$out/kde-src/packaging"
curl -fsSL "https://github.com/GunduLabs/gaze/archive/refs/tags/v$version.tar.gz" | tar xz -C /build/gaze --strip-components=1
python3 "$here/patch_gaze.py" source /build/gaze
for p in "$here"/../patches/gaze/*.patch; do
    patch -d /build/gaze -p1 --forward --no-backup-if-mismatch < "$p" || { echo "error: $(basename "$p") does not fit Gaze $version" >&2; exit 1; }
    echo "patched: $(basename "$p")"
done
python3 "$here/patch_gaze.py" kcm /build/gaze
cp -r /build/gaze/integrations/kde/kcm "$out/kde-src/integrations/kde/"
cp -r /build/gaze/packaging/gui "$out/kde-src/packaging/"
cd /build/gaze
cargo build --locked -p gazed -p gaze-cli --release -j"${OVERDRIVE_JOBS:-$(nproc)}"
install -m 0755 target/release/gazed "$out/bin/gazed"
install -m 0755 target/release/gaze "$out/bin/gaze"
echo "$version" > "$out/bin/version"
