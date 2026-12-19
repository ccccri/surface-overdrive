# Surface Overdrive system image.
#
#   podman build --build-arg BASE=quay.io/fedora-ostree-desktops/kinoite:44 --build-arg KVER=<kernel of BASE> \
#       --secret id=modkey,src=<key.pem> --secret id=modcert,src=<cert.der> -t surface-overdrive:44 .
#
# `ci/detect.sh` prints the build arguments. KVER must be exactly the kernel of BASE (label `ostree.linux`).
ARG BASE=quay.io/fedora-ostree-desktops/kinoite:44
ARG FEDORA=44

# ---- Stage 1: download the exact kernel sources and headers (cached while KVER does not change)
FROM registry.fedoraproject.org/fedora:${FEDORA} AS kernel-src
ARG KVER
RUN dnf -y install --setopt=install_weak_deps=False curl cpio rpm xz && dnf clean all
RUN set -eux; \
    ver=${KVER%%-*}; rest=${KVER#*-}; rel=${rest%.*}; arch=${KVER##*.}; \
    base=https://kojipkgs.fedoraproject.org/packages/kernel/$ver/$rel; \
    mkdir -p /dl /srpm; cd /dl; \
    curl -fsSL -O $base/$arch/kernel-devel-$KVER.rpm; \
    curl -fsSL -o kernel.src.rpm $base/src/kernel-$ver-$rel.src.rpm; \
    cd /srpm; rpm2cpio /dl/kernel.src.rpm | cpio -idm --quiet "./linux-$ver.tar.xz" "./patch-*-redhat.patch"; \
    test -s "linux-$ver.tar.xz"; ls patch-*-redhat.patch; \
    rm /dl/kernel.src.rpm

# ---- Stage 2: build and sign the modules
FROM registry.fedoraproject.org/fedora:${FEDORA} AS kmods
ARG KVER
COPY --from=kernel-src /dl /dl
RUN dnf -y install --setopt=install_weak_deps=False gcc make git kmod openssl elfutils-libelf-devel dwarves python3 /dl/kernel-devel-$KVER.rpm \
    && dnf clean all
COPY --from=kernel-src /srpm /srpm
COPY kmods /src/kmods
COPY patches/kernel /src/patches/kernel
COPY ci/build_kmods.py /src/ci/build_kmods.py
RUN --mount=type=secret,id=modkey --mount=type=secret,id=modcert \
    python3 /src/ci/build_kmods.py --kver "$KVER" --srpm-dir /srpm \
        --key /run/secrets/modkey --cert /run/secrets/modcert --work /work --out /out

# ---- The virtual camera of face unlock: v4l2loopback, signed like our other modules (ci/build_v4l2loopback.sh)
FROM kmods AS loopback
ARG KVER
RUN dnf -y install --setopt=install_weak_deps=False curl tar gzip && dnf clean all
COPY ci/build_v4l2loopback.sh /src/ci/
RUN --mount=type=secret,id=modkey --mount=type=secret,id=modcert \
    /src/ci/build_v4l2loopback.sh "$KVER" /run/secrets/modkey /run/secrets/modcert /out-loopback

# ---- Stage 3: libcamera rebuilt from Fedora's own package with our patches
# The version installed in the base image decides which SRPM is rebuilt (same version = same ABI as the PipeWire plugin).
FROM ${BASE} AS probe
RUN rpm -q --qf '%{VERSION}-%{RELEASE}' libcamera > /libcamera-nvr && rpm -qa --qf '%{NAME}\n' | grep '^libcamera' | sort > /libcamera-packages \
    && rpm -q --qf '%{VERSION}-%{RELEASE}' plasma-login-manager > /login-nvr \
    && rpm -q --qf '%{VERSION}-%{RELEASE}' plasma-pa > /plasma-pa-nvr \
    && rpm -q --qf '%{VERSION}-%{RELEASE}' powerdevil > /powerdevil-nvr \
    && rpm -q --qf '%{VERSION}-%{RELEASE}' iio-sensor-proxy > /iio-sensor-proxy-nvr \
    && rpm -q --qf '%{VERSION}-%{RELEASE}' plasma-discover > /discover-nvr \
    && rpm -q --qf '%{VERSION}-%{RELEASE}' pipewire > /pipewire-nvr \
    && rpm -q --qf '%{VERSION}-%{RELEASE}' plasma-desktop > /plasma-desktop-nvr \
    && rpm -q --qf '%{VERSION}-%{RELEASE}' plasma-keyboard > /plasma-keyboard-nvr

FROM registry.fedoraproject.org/fedora:${FEDORA} AS libcamera
COPY --from=probe /libcamera-nvr /libcamera-packages /
RUN dnf -y install --setopt=install_weak_deps=False rpm-build dnf-plugins-core python3 curl && dnf clean all
COPY ci/build_libcamera.sh ci/edit_libcamera_spec.py /src/ci/
COPY patches/libcamera /src/patches/libcamera
RUN /src/ci/build_libcamera.sh "$(cat /libcamera-nvr)" /src/patches/libcamera /out/rpms

# ---- PipeWire's libcamera plugin rebuilt against our libcamera with our patches (ci/build_spa_libcamera.sh): it now offers a frame
# rate, without which GStreamer applications recorded a frame every 2^31 seconds
FROM registry.fedoraproject.org/fedora:${FEDORA} AS spalibcamera
COPY --from=probe /pipewire-nvr /
COPY --from=libcamera /out/rpms /rpms
COPY ci/build_spa_libcamera.sh /src/ci/build_spa_libcamera.sh
COPY patches/pipewire /src/patches/pipewire
RUN /src/ci/build_spa_libcamera.sh "$(cat /pipewire-nvr)" /src/patches/pipewire /rpms /out

# ---- The task manager applet with "Force Quit" in its context menu (ci/build_taskmanager.sh); nothing comes out when the
# patch does not fit, and the image keeps Fedora's applet
FROM registry.fedoraproject.org/fedora:${FEDORA} AS taskmanager
COPY --from=probe /plasma-desktop-nvr /
COPY ci/build_taskmanager.sh ci/patch_taskmanager.py ci/patch_panel_hold.py /src/ci/
RUN /src/ci/build_taskmanager.sh "$(cat /plasma-desktop-nvr)" /out && mkdir -p /out/usr

# ---- The login screen rebuilt with the PIN and pattern pad (ci/build_login.sh); nothing comes out when the patch does not fit
FROM registry.fedoraproject.org/fedora:${FEDORA} AS login
COPY --from=probe /login-nvr /
RUN dnf -y install --setopt=install_weak_deps=False rpm-build dnf-plugins-core python3 curl diffutils && dnf clean all
COPY ci/build_login.sh ci/patch_unlock_pad.py ci/patch_login.py /src/ci/
RUN /src/ci/build_login.sh "$(cat /login-nvr)" /out/rpms

# ---- Plasma's sound controls rebuilt without "Raise maximum volume" (ci/build_plasma_pa.sh); nothing comes out when the patch does not fit
FROM registry.fedoraproject.org/fedora:${FEDORA} AS plasmapa
COPY --from=probe /plasma-pa-nvr /
RUN dnf -y install --setopt=install_weak_deps=False rpm-build dnf-plugins-core python3 curl diffutils && dnf clean all
COPY ci/build_plasma_pa.sh ci/patch_plasma_pa.py /src/ci/
RUN /src/ci/build_plasma_pa.sh "$(cat /plasma-pa-nvr)" /out/rpms

# ---- Plasma's on-screen keyboard with extra keys, clipboard, emoji, floating and split (ci/build_keyboard.sh); nothing comes out when the patch does not fit
FROM registry.fedoraproject.org/fedora:${FEDORA} AS keyboard
COPY --from=probe /plasma-keyboard-nvr /
RUN dnf -y install --setopt=install_weak_deps=False rpm-build dnf-plugins-core python3 curl diffutils patch && dnf clean all
COPY ci/build_keyboard.sh /src/ci/
COPY patches/plasma-keyboard /src/patches/plasma-keyboard
RUN /src/ci/build_keyboard.sh "$(cat /plasma-keyboard-nvr)" /out/rpms

# ---- The Brightness & Color popup scrolling vertically only (ci/build_powerdevil.sh); nothing comes out when the patch does not fit
FROM registry.fedoraproject.org/fedora:${FEDORA} AS powerdevil
COPY --from=probe /powerdevil-nvr /
RUN dnf -y install --setopt=install_weak_deps=False rpm-build dnf-plugins-core python3 curl diffutils && dnf clean all
COPY ci/build_powerdevil.sh ci/patch_powerdevil.py /src/ci/
RUN /src/ci/build_powerdevil.sh "$(cat /powerdevil-nvr)" /out/rpms

# ---- The accelerometer read every 150 ms instead of 700, so that the screen turns sooner (ci/build_iio_sensor_proxy.sh)
FROM registry.fedoraproject.org/fedora:${FEDORA} AS iiosensor
COPY --from=probe /iio-sensor-proxy-nvr /
RUN dnf -y install --setopt=install_weak_deps=False rpm-build dnf-plugins-core python3 curl && dnf clean all
COPY ci/build_iio_sensor_proxy.sh /src/ci/
RUN mkdir -p /out/rpms && /src/ci/build_iio_sensor_proxy.sh "$(cat /iio-sensor-proxy-nvr)" /out/rpms

# ---- Discover without an "Update Issue" for its own repeated firmware metadata download (ci/build_discover.sh); nothing comes
# out when the patch does not fit
FROM registry.fedoraproject.org/fedora:${FEDORA} AS discover
COPY --from=probe /discover-nvr /
RUN dnf -y install --setopt=install_weak_deps=False rpm-build dnf-plugins-core python3 curl diffutils && dnf clean all
COPY ci/build_discover.sh ci/patch_discover.py /src/ci/
RUN /src/ci/build_discover.sh "$(cat /discover-nvr)" /out/rpms

# ---- HID-BPF programs (compiled with the headers of the udev-hid-bpf release that Fedora ships)
FROM registry.fedoraproject.org/fedora:${FEDORA} AS hidbpf
ARG UHB_TAG=2.2.0-20251121
RUN dnf -y install --setopt=install_weak_deps=False clang llvm bpftool libbpf-devel curl tar gzip && dnf clean all
RUN mkdir /uhb && curl -fsSL "https://gitlab.freedesktop.org/libevdev/udev-hid-bpf/-/archive/${UHB_TAG}/udev-hid-bpf-${UHB_TAG}.tar.gz" \
    | tar xz -C /uhb --strip-components=1
COPY bpf/ /src/bpf/
RUN set -eux; mkdir -p /out/usr/lib/overdrive/bpf /tmp/obj; \
    for f in /src/bpf/*.bpf.c; do \
        b=$(basename "$f" .bpf.c); \
        clang -g -O2 -target bpf -D__TARGET_ARCH_x86 -I/uhb/src/bpf -c "$f" -o "/tmp/obj/$b.o"; \
        bpftool gen object "/out/usr/lib/overdrive/bpf/$b.bpf.o" "/tmp/obj/$b.o"; \
    done; ls -la /out/usr/lib/overdrive/bpf

# ---- The System Settings page, compiled against the exact KDE Frameworks of the base image
FROM ${BASE} AS kcm
RUN dnf5 -y install --setopt=install_weak_deps=False cmake ninja-build gcc-c++ extra-cmake-modules \
        kf6-kcmutils-devel kf6-ki18n-devel kf6-kcoreaddons-devel qt6-qtdeclarative-devel && dnf5 clean all
COPY kcm /src/kcm
RUN cmake -S /src/kcm -B /build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr -DKDE_INSTALL_USE_QT_SYS_PATHS=ON \
    && cmake --build /build && DESTDIR=/out cmake --install /build && find /out -type f

# ---- The noise suppression of the microphone: a small LADSPA plugin of ours on Fedora's rnnoise library (ladspa/overdrive_denoise.c)
FROM ${BASE} AS ladspa
RUN dnf5 -y install --setopt=install_weak_deps=False gcc rnnoise-devel ladspa-devel && dnf5 clean all
COPY ladspa /src/ladspa
RUN mkdir -p /out/usr/lib64/ladspa \
    && gcc -O2 -Wall -Wextra -Werror -fPIC -shared -o /out/usr/lib64/ladspa/overdrive_denoise.so /src/ladspa/overdrive_denoise.c -lrnnoise

# ---- Face unlock: the newest Gaze, its daemon rebuilt so that it runs without AVX2 (ci/build_gaze.sh). Unlike the Plasma
# patches, a patch that does not fit stops the build (D-029)
FROM registry.fedoraproject.org/fedora:${FEDORA} AS gaze
COPY ci/build_gaze.sh ci/patch_gaze.py ci/gundulabs.repo ci/gundulabs-repo.asc /src/ci/
COPY patches/gaze/ /src/patches/gaze/
COPY ci/gaze /src/ci/gaze
RUN /src/ci/build_gaze.sh /out

# ---- Gaze's page in System Settings with the switch of face unlock (ci/patch_gaze.py kcm), built against this Plasma
FROM ${BASE} AS gazekcm
RUN dnf5 -y install --setopt=install_weak_deps=False cmake extra-cmake-modules gcc-c++ make gettext qt6-qtbase-devel \
        qt6-qtdeclarative-devel kf6-kcoreaddons-devel kf6-ki18n-devel kf6-kcmutils-devel kf6-kirigami-devel && dnf5 clean all
COPY --from=gaze /out/kde-src /src
RUN cmake -S /src/integrations/kde/kcm -B /build -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr -DKDE_INSTALL_USE_QT_SYS_PATHS=ON \
    && cmake --build /build && install -D -m 0755 "$(find /build -name kcm_gaze.so)" /out/kcm_gaze.so

# ---- The bridge from the infrared camera and its LED to the virtual camera (ir/)
FROM ${BASE} AS irbridge
RUN dnf5 -y install --setopt=install_weak_deps=False gcc glibc-devel kernel-headers && dnf5 clean all
COPY ir /src/ir
RUN mkdir -p /out/usr/libexec/overdrive \
    && gcc -O2 -Wall -Wextra -Werror -o /out/usr/libexec/overdrive/irbridge /src/ir/overdrive_irbridge.c

# ---- The screen rotation animation: KWin's effect with two fixes (kwin-effect/rotation), built against the KWin of the base
# image (KWin effects have no stable binary interface)
FROM ${BASE} AS kwineffect
RUN dnf5 -y install --setopt=install_weak_deps=False kwin-devel cmake ninja-build gcc-c++ extra-cmake-modules qt6-qtbase-devel \
        qt6-qtdeclarative-devel libepoxy-devel libdrm-devel && dnf5 clean all
COPY kwin-effect/rotation /src/rotation
RUN cmake -S /src/rotation -B /build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr -DKDE_INSTALL_USE_QT_SYS_PATHS=ON \
    && cmake --build /build && DESTDIR=/out cmake --install /build && find /out -type f

# ---- Screen-sized copies of the default wallpaper (ci/wallpaper_sizes.sh): the 4096x4096 JPEG XL takes a second to decode on
# the Surface Go at every turn of the screen
FROM ${BASE} AS wallpaper
RUN dnf5 -y install --setopt=install_weak_deps=False libjxl-utils vips-tools && dnf5 clean all
COPY ci/wallpaper_sizes.sh /src/wallpaper_sizes.sh
RUN /src/wallpaper_sizes.sh /out

# ---- Stage 4: the image
# Layer order matters for updates: the tablet pulls only the layers that changed. What changes rarely (kernel modules, the initramfs, libcamera)
# comes first, what changes often (our files and the Python package) last.
FROM ${BASE}
ARG KVER
COPY --from=kmods /out/ /
COPY --from=loopback /out-loopback/ /
COPY image/rootfs/etc/plymouth/ /etc/plymouth/
RUN set -eux; \
    test "$(ls /usr/lib/modules)" = "$KVER"; \
    depmod -a "$KVER"; \
    for m in ov8865 ov5693 nxp_nci nxp_nci_i2c intel_hid v4l2loopback; do \
        modinfo -k "$KVER" -F filename "$m" | grep -q '/updates/' || { echo "$m does not resolve to updates/"; exit 1; }; \
    done
# Plymouth's configuration is copied into the initramfs: regenerate it so image/rootfs/etc/plymouth/plymouthd.conf takes effect.
# Without the drivers of graphics cards the Surface Go does not have (its GPU is Intel's): with them the initramfs was 240 MB,
# 150 of them NVIDIA and AMD firmware, and the firmware read it from the disk for about 12 s at every boot ("loader" in
# systemd-analyze: 15 s).
RUN set -eux; \
    DRACUT_NO_XATTR=1 dracut --no-hostonly --kver "$KVER" --reproducible --add ostree \
        --omit-drivers "nouveau amdgpu radeon" -f "/usr/lib/modules/$KVER/initramfs.img"; \
    chmod 0600 "/usr/lib/modules/$KVER/initramfs.img"; \
    echo "initramfs: $(stat -c %s "/usr/lib/modules/$KVER/initramfs.img") bytes"
# Replace the stock libcamera packages (only the ones the base image has) with the rebuilt ones, plus its GStreamer source:
# face unlock's daemon reaches the front camera with it (it runs as root, outside any PipeWire session).
COPY --from=libcamera /out/rpms /tmp/libcamera-rpms
COPY --from=libcamera /libcamera-packages /tmp/libcamera-packages
RUN set -eux; \
    files=""; \
    for name in $(cat /tmp/libcamera-packages); do \
        f=$(ls /tmp/libcamera-rpms/"$name"-[0-9]*.rpm | head -1); files="$files $f"; \
    done; \
    grep -qx libcamera-gstreamer /tmp/libcamera-packages || files="$files $(ls /tmp/libcamera-rpms/libcamera-gstreamer-[0-9]*.rpm)"; \
    dnf5 -y install --allowerasing $files; \
    rpm -q libcamera libcamera-ipa libcamera-gstreamer | grep -c overdrive | grep -qx 3; \
    gst-inspect-1.0 libcamerasrc >/dev/null; \
    rm -rf /tmp/libcamera-rpms /tmp/libcamera-packages; dnf5 clean all
COPY --from=spalibcamera /out/usr/lib64/spa-0.2/libcamera/libspa-libcamera.so /usr/lib64/spa-0.2/libcamera/libspa-libcamera.so
# the task manager with Force Quit, when ci/build_taskmanager.sh could make it (an empty /out/usr otherwise)
COPY --from=taskmanager /out/usr/ /usr/
# Hardware video encoding. The HD 615 encodes H.264 and HEVC, but Fedora's libva-intel-media-driver is built without
# those codecs (patents): only JPEG works. RPM Fusion's intel-media-driver is the same open source driver built whole; it
# installs in /usr/lib64/dri-nonfree, which Fedora's libva searches first. The RPM Fusion repositories (signed packages,
# keys from their release packages) are used for this step only and removed again: the tablet does not update from them.
# File lists are loaded for the release packages: on Fedora 45 they need the directory /usr/share/dnf5/libdnf.conf.d/,
# which dnf5 finds owned by libdnf5 only with them ("nothing provides" otherwise, 2026-11-03).
RUN set -eux; \
    f=$(rpm -E %fedora); \
    dnf5 -y install --setopt=optional_metadata_types=filelists \
        "https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-$f.noarch.rpm" \
        "https://mirrors.rpmfusion.org/nonfree/fedora/rpmfusion-nonfree-release-$f.noarch.rpm"; \
    if rpm -q libva-intel-media-driver; then dnf5 -y swap libva-intel-media-driver intel-media-driver; \
    else dnf5 -y install --setopt=install_weak_deps=False intel-media-driver; fi; \
    dnf5 -y remove rpmfusion-free-release rpmfusion-nonfree-release; \
    test -f /usr/lib64/dri-nonfree/iHD_drv_video.so; ! ls /etc/yum.repos.d/ | grep -q rpmfusion; \
    dnf5 clean all
# H.264 decoding: Fedora's FFmpeg (ffmpeg-free) decodes H.264 only through Cisco's OpenH264, and the base image has
# noopenh264, an empty stand-in: the videos of our camera app played nowhere (Qt Multimedia in the app, VLC; "Unable to
# create decoder", 2026-11-04). Cisco's real library, from the fedora-cisco-openh264 repository Fedora ships, decodes
# them (High profile included).
RUN set -eux; \
    if rpm -q noopenh264; then dnf5 -y --enablerepo=fedora-cisco-openh264 swap noopenh264 openh264; \
    else dnf5 -y --enablerepo=fedora-cisco-openh264 install openh264; fi; \
    rpm -q openh264; ! rpm -q noopenh264; \
    dnf5 clean all
# PySide6, for the camera app and the floating keyboard (Qt Quick windows written in Python). The base image shipped it
# until 2026-11-15; the next one, with Plasma 6.8.3, did not, and neither app started ("No module named 'PySide6'",
# 2026-11-16). It is installed by name, and what the apps import is tried, GStreamer's bindings and Qt sink included.
RUN set -eux; \
    dnf5 -y install --setopt=install_weak_deps=False python3-pyside6 python3-gobject gstreamer1-plugins-good-qt6; \
    python3 -c 'import PySide6.QtCore, PySide6.QtDBus, PySide6.QtGui, PySide6.QtNetwork, PySide6.QtQml, PySide6.QtQuick, PySide6.QtQuickControls2, PySide6.QtWidgets; import gi; gi.require_version("Gst", "1.0"); gi.require_version("GstApp", "1.0"); from gi.repository import Gst, GstApp'; \
    gst-inspect-1.0 qml6glsink >/dev/null; \
    dnf5 clean all
COPY ci/patch_acp_mic.py /tmp/patch_acp_mic.py
RUN python3 /tmp/patch_acp_mic.py && rm /tmp/patch_acp_mic.py
# The login screen with the PIN and pattern pad, when ci/build_login.sh could make it
COPY --from=login /out/rpms /tmp/login-rpms
RUN set -eux; \
    if ls /tmp/login-rpms/plasma-login-manager-[0-9]*.rpm >/dev/null 2>&1; then \
        files=""; for name in plasma-login-manager kcm-plasmalogin; do \
            if rpm -q "$name" >/dev/null; then files="$files $(ls /tmp/login-rpms/$name-[0-9]*.rpm)"; fi; \
        done; \
        dnf5 -y install $files; rpm -q plasma-login-manager | grep -q overdrive; \
    else echo "warning: stock login screen (password only)"; fi; \
    rm -rf /tmp/login-rpms; dnf5 clean all
# Plasma's sound controls without "Raise maximum volume", when ci/build_plasma_pa.sh could make them
COPY --from=plasmapa /out/rpms /tmp/pa-rpms
RUN set -eux; \
    if ls /tmp/pa-rpms/plasma-pa-[0-9]*.rpm >/dev/null 2>&1; then \
        dnf5 -y install /tmp/pa-rpms/plasma-pa-[0-9]*.rpm; rpm -q plasma-pa | grep -q overdrive; \
    else echo "warning: stock plasma-pa (with Raise maximum volume)"; fi; \
    rm -rf /tmp/pa-rpms; dnf5 clean all
# Plasma's on-screen keyboard with the image's additions, when ci/build_keyboard.sh could make it. Its floating mode
# is a layer-shell window (the QML module of layer-shell-qt, which Plasma itself needs).
COPY --from=keyboard /out/rpms /tmp/kb-rpms
RUN set -eux; \
    if ls /tmp/kb-rpms/plasma-keyboard-[0-9]*.rpm >/dev/null 2>&1; then \
        dnf5 -y install $(for p in $(rpm -qa --qf '%{NAME}\n' '*plasma-keyboard*'); do ls /tmp/kb-rpms/$p-[0-9]*.rpm; done); \
        rpm -q plasma-keyboard | grep -q overdrive; test -d /usr/lib64/qt6/qml/org/kde/layershell; \
    else echo "warning: stock plasma-keyboard (no extra keys, clipboard, floating or split)"; fi; \
    rm -rf /tmp/kb-rpms; dnf5 clean all
# The Brightness & Color popup that scrolls only vertically, when ci/build_powerdevil.sh could make it
COPY --from=powerdevil /out/rpms /tmp/pd-rpms
RUN set -eux; \
    if ls /tmp/pd-rpms/powerdevil-[0-9]*.rpm >/dev/null 2>&1; then \
        dnf5 -y install /tmp/pd-rpms/powerdevil-[0-9]*.rpm; rpm -q powerdevil | grep -q overdrive; \
    else echo "warning: stock powerdevil (brightness popup scrolls sideways too)"; fi; \
    rm -rf /tmp/pd-rpms; dnf5 clean all
# The accelerometer read more often, when ci/build_iio_sensor_proxy.sh could make it
COPY --from=iiosensor /out/rpms /tmp/iio-rpms
RUN set -eux; \
    if ls /tmp/iio-rpms/iio-sensor-proxy-[0-9]*.rpm >/dev/null 2>&1; then \
        dnf5 -y install /tmp/iio-rpms/iio-sensor-proxy-[0-9]*.rpm; rpm -q iio-sensor-proxy | grep -q overdrive; \
    else echo "warning: stock iio-sensor-proxy (turns start up to 0.7 s late)"; fi; \
    rm -rf /tmp/iio-rpms; dnf5 clean all
# Discover without the "Update Issue" at every start, when ci/build_discover.sh could make it
COPY --from=discover /out/rpms /tmp/discover-rpms
RUN set -eux; \
    if ls /tmp/discover-rpms/plasma-discover-libs-[0-9]*.rpm >/dev/null 2>&1; then \
        # the same subpackages as the base has (they require one another at exactly one version-release)
        dnf5 -y install $(for p in $(rpm -qa --qf '%{NAME}\n' 'plasma-discover*'); do ls /tmp/discover-rpms/$p-[0-9]*.rpm; done); \
        rpm -q plasma-discover-libs | grep -q overdrive; \
    else echo "warning: stock plasma-discover (Update Issue for fwupd's repeated download)"; fi; \
    rm -rf /tmp/discover-rpms; dnf5 clean all
# then the lock screen, and PAM (after the login package, which brings its own PAM file), the default panel and no user picture
COPY ci/patch_lockscreen.py ci/patch_unlock_pad.py ci/patch_pam.py ci/patch_dimscreen.py ci/patch_plasma_defaults.py ci/patch_desktop_hold.py /tmp/
RUN python3 /tmp/patch_lockscreen.py && python3 /tmp/patch_unlock_pad.py lockscreen \
    && python3 /tmp/patch_unlock_pad.py lockscreen-footer && python3 /tmp/patch_pam.py \
    && python3 /tmp/patch_dimscreen.py \
    && python3 /tmp/patch_desktop_hold.py \
    && python3 /tmp/patch_plasma_defaults.py panel && python3 /tmp/patch_plasma_defaults.py noface \
    && python3 /tmp/patch_plasma_defaults.py clock \
    && python3 /tmp/patch_plasma_defaults.py wallpaper \
    && rm /tmp/patch_lockscreen.py /tmp/patch_unlock_pad.py /tmp/patch_pam.py /tmp/patch_dimscreen.py /tmp/patch_plasma_defaults.py /tmp/patch_desktop_hold.py
# What the sound filters inside the built-in devices need (src/overdrive/audio): the limiter after the speaker boost, and the
# library and plugin of the microphone noise suppression.
RUN dnf5 -y install --setopt=install_weak_deps=False ladspa-swh-plugins rnnoise && dnf5 clean all \
    && test -f /usr/lib64/ladspa/fast_lookahead_limiter_1913.so
COPY --from=ladspa /out/ /
# Fedora lists every AirPlay receiver of the network as a sound output (a Mac shows up as speakers). Those that ask for Apple's
# pairing cannot play, and choosing one silences the tablet: no AirPlay outputs.
RUN dnf5 -y remove pipewire-config-raop && dnf5 clean all && ! test -e /usr/share/pipewire/pipewire.conf.d/50-raop.conf
# Android apps (games among them) through Waydroid: the kernel already has binder (Rust) and binderfs. The Android images,
# the ARM translation and the apps live in /var/lib/waydroid and the user's home, so they survive image updates.
RUN dnf5 -y install --setopt=install_weak_deps=False waydroid && dnf5 clean all \
    && test -f /usr/share/dbus-1/system.d/id.waydro.Container.conf && rpm -q waydroid-selinux
RUN ldd /usr/lib64/ladspa/overdrive_denoise.so | grep -q "librnnoise.*=> /"
# Face unlock, off until the owner turns it on (the switch on Gaze's page, or `overdrivectl face on`): Gaze with our daemon and command
# line and Fedora's ONNX Runtime, set up for the Surface's two cameras (src/overdrive/face.py). The package wires Plasma's lock
# screen when installed: taken back here. The checks stop the build when a new Gaze no longer fits (D-029).
COPY --from=gaze /out/bin/ /tmp/gaze/
COPY --from=gazekcm /out/kcm_gaze.so /tmp/gaze/
COPY ci/gundulabs.repo ci/gundulabs-repo.asc src/overdrive/face.py /tmp/gaze/
RUN set -eux; \
    cp /tmp/gaze/gundulabs-repo.asc /etc/pki/rpm-gpg/RPM-GPG-KEY-gundulabs; cp /tmp/gaze/gundulabs.repo /etc/yum.repos.d/; \
    v=$(cat /tmp/gaze/version); \
    dnf5 -y install --setopt=install_weak_deps=False "gaze-$v" "gaze-kde-$v" onnxruntime; \
    rm /etc/yum.repos.d/gundulabs.repo /etc/pki/rpm-gpg/RPM-GPG-KEY-gundulabs; \
    install -m 0755 /tmp/gaze/gazed /usr/bin/gazed; install -m 0755 /tmp/gaze/gaze /usr/bin/gaze; \
    kcm=/usr/lib64/qt6/plugins/plasma/kcms/systemsettings/kcm_gaze.so; test -f "$kcm"; install -m 0755 /tmp/gaze/kcm_gaze.so "$kcm"; \
    grep -qa refreshSurfaceFace "$kcm"; \
    /usr/bin/gaze-kde-pam disable; \
    if grep -rl pam_gaze /etc/pam.d /usr/lib/pam.d; then echo "error: Gaze is still on a PAM stack"; exit 1; fi; \
    # no stamp: a tablet whose configuration was changed in Gaze's page keeps it, and gets these settings at gazed's next start
    python3 -c 'import sys; sys.path.insert(0, "/tmp/gaze"); import face; face.configure(stamp=None)'; \
    if systemctl is-enabled gazed.service; then echo "error: gazed is enabled by default"; exit 1; fi; \
    test -f /usr/lib64/libonnxruntime.so.1; test -f /usr/lib64/security/pam_gaze.so; \
    for word in ir_source_marker ir_source_driver parallel_capture ir_model libcamera: GAZE_CPU_ORT_PATH 50-surface-overdrive.conf; do \
        grep -qa "$word" /usr/bin/gazed; done; \
    grep -qa 50-surface-overdrive.conf /usr/bin/gaze; \
    grep -q enable-login /usr/bin/gaze-kde-pam; \
    if ldd /usr/bin/gazed /usr/bin/gaze | grep "not found"; then exit 1; fi; \
    rm -rf /tmp/gaze; dnf5 clean all
COPY --from=irbridge /out/ /
COPY --from=hidbpf /out/ /
COPY --from=kcm /out/ /
COPY --from=kwineffect /out/ /
COPY --from=wallpaper /out/ /
# every other size of the default wallpaper becomes a link to the screen-sized copy of its orientation (ci/wallpaper_sizes.sh)
COPY ci/wallpaper_sizes.sh /tmp/wallpaper_sizes.sh
RUN bash /tmp/wallpaper_sizes.sh link && rm /tmp/wallpaper_sizes.sh
# "Sound and EQ", "Power Management", "Drawing Tablet", "Software Update", "Screen Locking" and "About this System" are pages of ours that show the Plasma page inside: take the Plasma
# pages out of the sidebar (they stay loadable from overdrive-stock; the About page goes where only Info Center looks, which uses it too). A page Plasma has renamed is simply left where it is; ours then says it could not load it.
# System Settings itself moves aside: image/rootfs/usr/bin/systemsettings sends the old page names to our pages and then runs it.
RUN set -eux; \
    kcms=/usr/lib64/qt6/plugins/plasma/kcms; mkdir -p "$kcms/overdrive-stock"; \
    for k in kcm_pulseaudio kcm_powerdevilprofilesconfig kcm_tablet kcm_updates kcm_screenlocker; do \
        if [ -f "$kcms/systemsettings/$k.so" ]; then mv "$kcms/systemsettings/$k.so" "$kcms/overdrive-stock/"; \
        else echo "warning: $k is not in the base image"; fi; \
    done; \
    if [ -f "$kcms/kcm_about-distro.so" ]; then mkdir -p "$kcms/kinfocenter"; mv "$kcms/kcm_about-distro.so" "$kcms/kinfocenter/"; \
    else echo "warning: kcm_about-distro is not in the base image"; fi; \
    mkdir -p /usr/libexec/overdrive/stock; mv /usr/bin/systemsettings /usr/libexec/overdrive/stock/systemsettings
COPY image/rootfs/ /
COPY src/ /usr/lib/overdrive/python/
# our two icons live in the fallback icon theme: its cache has to learn about them
RUN gtk-update-icon-cache -f /usr/share/icons/hicolor 2>/dev/null || true
# Firefox's own default permissions plus the microphone for google.com (the voice search button; read through
# permissions.manager.defaultsUrl, see browser/defaults/preferences/surface-overdrive.js). Default permissions also hold
# in private windows. unzip warns about omni.ja's layout and exits 1, but reads it.
RUN set -eu; f=/usr/lib64/firefox/browser/defaults/surface-overdrive-permissions; \
    unzip -p /usr/lib64/firefox/browser/omni.ja defaults/permissions > "$f" || true; grep -q uitour "$f"; \
    printf '\n# Surface Overdrive: Google voice search\norigin\tmicrophone\t1\thttps://www.google.com\n' >> "$f"
ARG BASE_DIGEST=unknown
ARG SOURCE_SHA=unknown
LABEL org.opencontainers.image.title="Surface Overdrive" \
      org.surfaceoverdrive.base-digest="${BASE_DIGEST}" \
      org.surfaceoverdrive.source-sha="${SOURCE_SHA}" \
      org.opencontainers.image.source="https://github.com/ccccri/surface-overdrive"
