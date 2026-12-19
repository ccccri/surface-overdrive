#!/bin/bash
# The v4l2loopback module (the virtual camera the infrared bridge feeds), built for the base image's kernel and signed with
# the module key. usage: build_v4l2loopback.sh <kver> <key.pem> <cert.der> <out root>
set -euo pipefail
kver=$1 key=$2 cert=$3 out=$4
version=0.15.4
sum=21a17702648aa6a937b88a93bd71ef9f547815ead28719cafcfcc247396643dc
mkdir -p /build/v4l2loopback
cd /build
curl -fsSL -o v4l2loopback.tar.gz "https://github.com/v4l2loopback/v4l2loopback/archive/refs/tags/v$version.tar.gz"
echo "$sum  v4l2loopback.tar.gz" | sha256sum -c -
tar xzf v4l2loopback.tar.gz -C v4l2loopback --strip-components=1
make -C "/usr/src/kernels/$kver" M=/build/v4l2loopback modules -j"${OVERDRIVE_JOBS:-$(nproc)}"
ko=/build/v4l2loopback/v4l2loopback.ko
"/usr/src/kernels/$kver/scripts/sign-file" sha256 "$key" "$cert" "$ko"
[ "$(modinfo -F vermagic "$ko" | cut -d' ' -f1)" = "$kver" ]
install -D -m 0644 "$ko" "$out/usr/lib/modules/$kver/updates/v4l2loopback.ko"
