# Knowledge: how things work here, and what has already gone wrong

Technical lessons, recipes and traps, sorted by subject. Each one cost somebody time. Add yours at the end of its section (date in
brackets), and **delete or correct** an item that turns out wrong. Facts about who the owner is are in `CONTEXT.md`, decisions in `DECISIONS.md`.

## 1. Working on the tablet over ssh

- `ssh surface` gives a shell **without** the graphical session. For anything that draws, talks to KWin, Plasma or polkit, source `tools/dev/tablet-env.sh`
  (copy it to the tablet first: `scp tools/dev/tablet-env.sh surface:/var/tmp/overdrive-env.sh`). It copies the session environment from the user systemd manager and defines
  `shot NAME` (a spectacle screenshot to `/var/tmp/vis/NAME.png`; `scp` it back and look at it, downscale big ones).
- **Start GUI apps with `systemd-run --user --collect --unit NAME app`**, not straight from the ssh shell: an app started from ssh is not in the graphical session, so polkit dialogs never
  show and portals refuse. Stop them with `systemctl --user stop NAME` (and `pkill -x name` for a leftover).
- **Never `pkill -f 'pattern'` where the pattern also appears in your own command line**: it kills your shell (exit 144). Use `pkill -x name`, or `^...[.]`-style patterns.
- Before the owner has logged in on the tablet, user services (pipewire, wireplumber) start without access to the devices; do not leave them running at the login screen.
- Never type a password blind into whatever has focus: look at a screenshot first for the polkit dialog. `sudo -k -S` in scripts, or a cached sudo eats the first stdin line.
- Root on the tablet: `printf '%s\n' "$PW" | ssh surface "sudo -S -p '' bash -c '...'"` with the password only in an environment variable of your own session (D-025).
- **Test deployments go to an overlay**: `sudo ostree admin unlock` (says "already in unlocked state" when it is), then write files into `/usr`. **Install next to the target and `mv` over it**
  (`install -D file target.new && mv -f target.new target`): overwriting a library that is in use crashes whatever has it open. The overlay vanishes at the next restart, by design.
- After a restart, check what the tablet really runs: `rpm-ostree status`, `rpm -q plasma-keyboard` (ends `.overdrive1`), `python3 -c 'import PySide6'`, `systemctl --user --failed`.
  Failed units that are not ours (`systemd-remount-fs`, `drkonqi-coredump-pickup` once) are stock Fedora noise.
- `rpm-ostree upgrade` downloads and stages; the owner decides the restart. Never restart the tablet on your own when they might be using it.
- Look at the tablet before using it: its screen may be in use. A screenshot that is identical twenty seconds apart means it is idle. Do not tap anything the owner may be touching
  (a Discover page with delete buttons was open once).
- The tablet's screen can be put to brightness 0 with `echo 0 | sudo tee /sys/class/backlight/intel_backlight/brightness` (the raw maximum of the Intel backlight is 1500; PowerDevil's own scale is different) and its
  sleep prevented with `systemd-run --user kde-inhibit --power --screenSaver sleep N`. Restore both when done (D-024).

## 2. Virtual input and looking at the screen

- A virtual **finger** (`tools/dev/uinput_touch.py W H`, commands on stdin: `tap`, `hold`, `swipe`, `path`, `wait`), a virtual **mouse** (`uinput_mouse.py`), **pen** (`uinput_pen.py`), **scroll**, and
  **typing** (`uinput_type.py`, for the login screen). They need root (`/dev/uinput`) or a seat user with access (Fedora KDE gives the logged-in seat user access through KDE Connect's udev rule).
- The **first tap of each new virtual device is lost** (the compositor needs a moment): start with a harmless tap, or wait 1.5 s after creating it.
- Touch coordinates in portrait are rotated: use the mouse with width and height swapped instead. The **simulated touch does not reach the real lock screen or login screen**
  (the keyboard never opens); the simulated mouse does. The `kscreenlocker_greet --testing` and `plasma-login-greeter --test` windows are safe test benches (touch does not reach them, mouse does).
- A mouse click gives a window focus; a virtual finger does not necessarily. A slow press, a stay, then a slide (hold and drag) is needed for long-press and space-bar gestures: add such
  a command to your copy of the tool when you need it (`hold X Y` then moving while down).
- Screen recording from remote: portal ScreenCast. Screenshots: `spectacle -b -n -f -o file.png` (inside the session environment).
- `wl-copy` over ssh keeps the connection open until it is killed: run it in the background or `pkill -x wl-copy`.
- Reddit is unreadable from here (403, mirrors refused); do not plan on it.

## 3. Builds, CI and the image

- `Containerfile` is multi-stage on `quay.io/fedora-ostree-desktops/kinoite:45`. A **patched RPM stage** (libcamera, pipewire's libcamera plugin, plasma-pa, powerdevil, discover, the task manager,
  the login screen, the keyboard) follows one pattern: fetch the SRPM of **exactly** the version in the base from Koji, `rpmbuild -bp` it, apply our patch or Python patcher to the tree, turn the
  difference into one more `Patch9000:` of the spec, build with release `.overdrive1`. **If the patch does not apply, nothing is built and the stock package stays, with a warning line in the log.**
  So after any base update read the log for `skipped:` / `warning:` lines (`gh run view <id> --log | grep -E "warning: |skipped: |patched: "`).
- Python patchers under `ci/patch_*.py` edit Plasma's QML/C++ in place and **refuse (skip) rather than guess** when the file differs; each has a unit test in `tests/`. When Plasma fixes the bug
  itself the patcher says `already ...` and the stage can be deleted (see `docs/UPSTREAM-WORKAROUNDS.md`).
- libcamera patches (`patches/libcamera/NNNN-name.patch`, numbered in order, applied after Fedora's; `since-<version>/` directories hold adaptations for newer libcamera) are written against the
  tree **after** the earlier ones. To work on one: run `ci/build_libcamera.sh <nvr> patches/libcamera /out/rpms` in a persistent `fedora:45` container (the tree stays in `/build/BUILD/...`), then edit,
  `diff -u`, and number the new patch. `rpmbuild -bp` alone gives the fully patched tree for reading. A header with `From:`/`Subject:` and a body that explains the *why* and the measurements.
- The keyboard patch is one file; use `tools/dev/keyboard-dev.sh` (setup, build, export, deploy).
- **Builds on the PC must be throttled**: a full uncached build froze it once (12 of 14 GB RAM). `OVERDRIVE_JOBS` (default: half the CPUs) is honoured by `ci/build_kmods.py` and `ci/build_libcamera.sh`.
  Do not run a full build while the owner is working on the PC; use `podman build --memory`.
- CI: one job per push to `main` and a daily one (cron 04:17 UTC; GitHub often starts it hours late); an Issue opens on failure and closes when it works again. Runs queue in order
  (`cancel-in-progress: false`): **do not cancel** them. GitHub keeps one running and one *pending* run per branch, so a pending run is shown `cancelled` when a newer push queues behind it: that is not a failure of the code. The image is not cosign-signed (the tablet pulls `ostree-unverified-registry`); kernel modules are signed with the
  CI key (private key only in the repository's secrets; `ci/mok.der` is the public certificate).
- `raw.githubusercontent.com` can serve an older `bootstrap.sh`/installer for about five minutes after a push.
- Fedora changes under you: a new base once removed `python3-pyside6` (the camera app and keyboard stopped starting: now installed by name and import-checked in the Containerfile), once changed Plasma to 6.8
  (lock screen and rotation effect patches had to be redone), once broke RPM Fusion's release package on F45 (`--setopt=optional_metadata_types=filelists`).
- A Python **package must not share a name with a module** next to it: `overdrive/osk/` hid `overdrive/osk.py` and would have killed the lock-screen keyboard guard. `tests/test_launchers.py` imports
  everything every launcher names.
- Run the tests with `PYTHONPATH=src python3 -m unittest discover -s tests` (about 250, a few seconds). `qmllint`, `pyflakes` and ShellCheck are used by hand when available.

## 4. Cameras (libcamera 0.7.2 IPU3, patches 0001-0049)

- The IPA must be **really signed**: Fedora's spec re-signed the stripped IPA modules at a path libcamera 0.7 no longer uses, so libcamera ran the IPA isolated in its own process at normal priority; under
  load it fell behind and streams stopped after ~8 frames. Fixed in `ci/build_libcamera.sh` (2026-11-06).
- Frame bookkeeping lives in `frames.cpp` (`IPU3Frames::create/tryComplete`); `ipu3.cpp` has the pipeline handler: `queuePendingRequests`, `cio2BufferReady`, `imguOutputBufferReady`
  (where `temporalDenoise`, `colourGrade` (saturation/hue/temperature/tint and **sharpening**), `rememberFrame` run), `concealBlankFrame` and `startupGarbage` (the first frames after a start are black or garbage).
  The IPA algorithms (`src/ipa/ipu3/algorithms/`: agc, awb, af, blc, lsc, tone_mapping, noise_reduction) read the **live profile** (`LiveProfile`) every frame.
- Open bug (T-12): changing the profile (e.g. sharpness) during a front 2560x1920 stream with sharpness above zero once stopped the camera until `wireplumber@video-capture` was restarted
  (`Request N never completed`, then `CIO2 buffer underrun`; no busy thread; not reproducible with extra DEBUG logging, so timing). Patch 0049 removes the likely trigger (30 ms of sharpening on the pipeline thread).
- Colour: the kernel's default colour conversion is analogue full-range; patch 0029 programs BT.709 limited range and declares Rec709. Front camera contrast 0.7 in the owner's profile.
- Front low-light: AE capped at 33 ms for a steady 30 fps; the black level follows the gain (0043); software TNR with remembered noise and 8x8 motion blocks (0028, 0040, 0045, 0046);
  hardware TNR3 in the IPA (0039). Hardware Y_EE_NR does nothing (video firmware), IEFD/XNR3 ~nothing, ANR is a 1:1 blur; judge trails by looking at crops, the metrics mislead.
- The rear sensor's 15 fps in full resolution is the 144 MHz pixel clock; 288 MHz and other MIPI dividers broke the picture (abandoned, D-014). Pixel rates in the patches are measured.
- Calibration: our own, from a monitor used as a light box (`tools/calib/screen.py` serves a page, flats, colour patches), LSC from raw only, no iterative tweaking; black level per mode in `ov8865.yaml`.
- Tools: `tools/dev/camera_stress.sh`, `rear_stress.sh`, `luma_series.py`, `camera_sharp_stall.sh`, `sharpen_bench.cpp`. gst test streams need caps or stream properties:
  `pipewiresrc target-object=<node> ! video/x-raw,... ! ...` (without caps GStreamer 1.28 says "target not found"); `pipewiresrc` into `vah264enc` needs a `queue` between.
- PipeWire/WirePlumber: one wireplumber instance for the cameras (`wireplumber@video-capture`, suspend timeout 0.05 s so switching cameras works); the camera boost service holds the
  "performance" power profile while a camera streams (24.6 to 28.7 fps on battery). Browsers get the cameras without patches; Firefox default 1280x960.
- The camera app: `qml6glsink` preview (zero-copy) and **no `tee`+`appsink` next to it** (it froze the preview after four frames); stop on a thread; MP4 is fragmented every second so an interrupted video stays playable.
  Pausing while hidden or locked is in `cameraapp.should_pause`.
- The camera's LED is on while any camera streams: never run camera tests while the owner sleeps in the room (D-024).

## 5. Audio

- Boost, equalizer, limiter and microphone enhancement are PipeWire filter graphs **loaded into the real nodes** with `pw-cli set-param ... audioconvert.filter-graph.0` (`src/overdrive/audio/graph.py`);
  PipeWire does not report the graph back, so a marker file in `$XDG_RUNTIME_DIR/surface-overdrive/` records node serial and version. Live controls are `"node:Control"` params; the Sound page streams
  values with `overdrivectl audio serve`.
- Do not patch the speaker ACP path for jack state (it made the headphones "unknown" and would break auto-switch). Writing a huge value to an IIO `sampling_frequency` froze gyro reads (clamped 1-100 now).
- `audio-route` once used 9 % CPU because a sink-input matched "sink": keep matches exact. The image also patches the ACP microphone profile paths (`ci/patch_acp_mic.py`: read it before touching audio profiles).

## 6. Settings pages (KCM, QML)

- Pages are C++ plugins with QML in `kcm/<page>/`, shared QML in `kcm/common/qml` (`Adjust`, `HelpLabel`, `Section`, `StockMerged`, `StockWithSide`, `Bars`); the backend is Python in `src/overdrive/`, called through
  `overdrivectl`. Try a page without installing: `tools/dev/build_kcm.sh` and `QT_PLUGIN_PATH`; on the tablet `systemd-run --user kcmshell6 kcm_overdrive_<page>`.
- Some pages **wrap Plasma's own page** (Sound and EQ, Drawing Tablet, Power Management, About this System, Software Update): the stock plugin is moved to `plasma/kcms/overdrive-stock` (or `kinfocenter`) and a
  wrapper `/usr/bin/systemsettings` remaps old ids and keeps `$0` so `kinfocenter` still starts as Info Center.
- Drawing Tablet: the stock page is loaded 0.5 s late, otherwise System Settings dies with the Wayland `tablet_added` protocol error when started through the sidebar.
- QtQuick combo boxes are **not modal**: a tap outside closes them and also reaches what is underneath (it moved sliders). All pages use the modal lists of `common/qml/Bars.qml`. Binding loops come from
  `currentIndex` being lost when a model changes: use delayed bindings.
- A `Flickable` that fits must stay still, or a touch drag moves the whole page (`Bars.qml` keeps every Flickable non-interactive when it fits). Wallpaper page: `ci/patch_plasma_defaults.py wallpaper`.
- A long-running reader is one `overdrivectl ... follow` process that ends with the page; **never** start a process per refresh (627 piled-up `overdrivectl sensors` readers once brought the tablet down). The backend
  limits itself to 12 concurrent `overdrivectl` calls.
- Never remove applets from a Plasma update script: it broke the panel at the first login (2026-11-13). The panel defaults are edited by `overdrive-panel-defaults` before plasmashell starts.
- Icon names must not start with `preferences-`; American spelling; no German/Italian strings.

## 7. Lock screen and login

- PIN and pattern unlock: `unlock.py`, `patch_pam.py`, `patch_unlock_pad.py`, `build_login.sh`, `kcm/screenlock`. The pad is sized from the screen. A layout loop (`prompts.children[2]` was the box itself) once ran the greeter at 100 % CPU.
- `overdrive-osk-guard` switches the on-screen keyboard back **on** while the screen is locked and off again after unlocking if it was the one that turned it on, and tells the unlock code the user is in.
- Log out only through `org.kde.Shutdown` (`loginctl terminate-session` breaks the session). A temporary autologin for tests (`/etc/plasmalogin.conf.d/zz-overdrive-test-autologin.conf` + restart `plasmalogin`) is removed at once.
- The owner's PIN and pattern exist and are **never** written or tried by an agent (D-023). `kscreenlocker_greet --testing` is the safe place to try the pad.
- Capturing the greeter or the locked screen needs root (`ffmpeg -f kmsgrab`).

- **Lock screen stalls = look at its main thread** (2026-12-18): `sudo eu-stack -p $(pgrep -f kscreenlocker_greet | head -1)` during the stall.
  A turn back to landscape froze it 5.3 s decoding Fedora's 4096x4096 JPEG XL wallpaper (Plasma's packagefinder picks a file by the size it is
  asked for, and the lock screen asks for one that is not the screen's). Fixed by `ci/wallpaper_sizes.sh link`. Rotate without the sensor:
  `kscreen-doctor output.1.rotation.left|normal` (works on the lock screen); `monitor-sensor --accel` timestamps the sensor.
- **Lock screen layout facts:** the greeter starts with the prompts hidden (every item 0 high) and is a new process at every lock; the
  MediaControls Loader stays visible and 54 px high while its item is hidden; `console.warn` reaches `journalctl --user`, `console.log` does not.

## 8. KWin, Plasma and the on-screen keyboard

- **Looking at the lock screen without locking** (2026-12-19): copy the shell package to a folder, add to LockScreenUi.qml a Timer that sets the state and one that calls
  `grabToImage(...).saveToFile()`, run `kscreenlocker_greet --testing` with that folder first in XDG_DATA_DIRS, QT_QPA_PLATFORM=offscreen, QT_QUICK_BACKEND=software (picture 800x600).
- Any shortcut that carries a result from one frame to the next must be checked again on the frame that unlocks (2026-12-19, patch item 16).
- The models of Gaze expect normally lit pictures: the tablet's infrared frames (mean 5-20 of 255) must be brightened before the eye model (2026-12-19).
- KWin's `forceActivate` shows the on-screen keyboard even when it is switched off (`mode` 0): whoever calls it must read `mode` first.

- KWin (6.8.3 source read): an **input panel** (the keyboard) is always placed at the bottom centre by the bounding box of its input region, and the focused window is kept clear of it; therefore the floating keyboard is a
  second, layer-shell overlay window (`org.kde.layershell`) and the real input panel stays behind as one point. A keysym sent by an input method **loses its modifiers** for text-input-v3 clients, so Ctrl/Alt/Meta
  combinations and Esc/F-keys/arrows go out through our own `/dev/uinput` keyboard (`src/extrakeys.cpp` in the patch). `/dev/uinput` is writable by the seat user.
- KWin starts the input method again **only when told that `kwinrc [Wayland] InputMethod` changed**: `kwriteconfig6 --notify --file kwinrc --group Wayland --key InputMethod ""`, wait, then the same key with
  `/usr/share/applications/org.kde.plasma.keyboard.desktop` (and remove the key from the file: the value is the default; never `--delete` it, that hides the system default). `tools/dev/keyboard-dev.sh restart-remote` does it.
- `org.kde.KWin /VirtualKeyboard` has `mode` 0 off / 1 touch / 2 always, `active` (follows text-field focus), `visible`, `forceActivate`, `willShowOnActive`. With the last input from a mouse or a hardware keyboard KWin keeps the panel back
  (`visible` false): good, the floating keyboard follows it through `InputPanelWindow.shown`.
- Qt VirtualKeyboard styles are looked up in the **system's** directory whatever the import path says: to test a locally built keyboard on the PC use `bwrap` to bind the built style, layouts and QML module over the
  system ones.
- Settings of the keyboard are `~/.config/plasmakeyboardrc` (`floating`, `floatX/Y/Width/Height`, `splitLayout`, `extraKeysVisible`, `enabledLocales`...). Fedora's Qt writes QML warnings to the journal, not stderr, when stderr
  is not a terminal: `journalctl --user -b -o cat | grep '\.qml'`.
- The Plasma keyboard's long-press popups and the space-bar gestures: the first press of a gesture can be lost in tests; the menu opens on a 0.55 s hold and a slide cancels it into a cursor move.
- Fedora's `plasma-keyboard` ships layouts in `/usr/share/plasma/keyboard/layouts/<locale>/main.qml` (fallback and `it_IT` are ours to change); `QT_VIRTUALKEYBOARD_LAYOUT_PATH` is set by the program.
- KWin effect `screentransform` (rotation animation) shows garbage in the newly exposed area; our own `kwin-effect/rotation` (KWin's Transform effect with fixes) replaces it. Auto-rotate is Plasma's own (Display Configuration), not a widget of ours.
- Screen lock auto-lock and sleep on the tablet: set by the owner. Do not change them (D-023); to stay awake use an inhibitor (section 1).

## 9. Packaging, services and Python

- Everything we ship at runtime is in the image: `image/rootfs/` (files), `src/overdrive` (`/usr/lib/overdrive/python`), launchers in `/usr/bin` and `/usr/libexec/overdrive` (three lines each). The tablet needs no clone.
- User units are enabled through `image/rootfs/usr/lib/systemd/user/*.wants`; a beta service must be **off by default** and enabled by a command (`overdrivectl ... on`).
- Settings the user chooses live under `~/.config/surface-overdrive/`; the export/import in Software Update has an allow-list of paths: add new files there.
- Reports (`overdrivectl report`) are scrubbed (NFC tag contents, serials); the repository is public and the owner attaches the file by hand.
- Python 3.15 on the tablet and the PC; no pytest, plain `unittest`. QML files can be linted with `qmllint` where installed; noise from Kirigami's own files is normal.

## 10. Hardware and power notes

- The tablet loses charge when powered off and sometimes powers itself off after hours of use (upstream linux-surface issues #1111, #1227, cause unknown). A pstore dump at every shutdown is kept in the journal:
  `journalctl -b -1 -t systemd-pstore`.
- NFC polling period 50 ms in the patched driver (a modprobe file is not enough: the module loads from the initramfs). The reader works through the back of the tablet behind the right corner.
- The pen's side button is MiddleButton in Qt and only arrives with movement; the top button sends Meta+F20/F19/F18 (F20 is MicMute: a bare F20 mutes the system microphone), recognised by XKB keycodes 196-198;
  it is the camera shutter in the camera app.
- The initramfs was trimmed (`dracut --omit-drivers "nouveau amdgpu radeon"`): boot 50 to 43 s.
- Every image build logs `dracut-install: ERROR: installing '/root'` once; images boot; not looked into.
- `systemd-remount-fs` failing on composefs is stock Kinoite and harmless.

## Editing a libcamera patch (lesson of 2026-11-23)

Patches of `patches/libcamera/` overlap: 0022 changes lines that 0003 adds, so even a comment-only edit of an early patch can make a later one fail
("1 out of N hunks FAILED") and with it the whole image build. After any edit of a patch, run the prep stage in a container before pushing:
`ci/build_libcamera.sh` with `rpmbuild -bb` replaced by `rpmbuild -bp` (a few minutes, no compilation) and look for `FAILED`.

## Power profiles cost a lot on bootc (2026-12-03)

TuneD 2.28 injects a synthetic `bootloader` unit into every profile on bootc systems (`daemon.py` `_ensure_bootloader_unit`), so every profile switch
runs `rpm-ostree status`, `bootc loader-entries set-options-for-source --source tuned` ("No changes needed"), remounts the root file system and logs
SELinux `mac_admin` denials from `chcon`. Never switch profiles in a loop: `camboost` keeps its hold 20 s after the camera stops. A test that opened and
closed camera streams fifty times in a minute made the tablet unreachable over ssh (ping still answered) until it was forced off.
Also: `HoldProfile` called over ssh fails with "Invalid bus name: may not be empty" (polkit refuses a non-graphical caller and TuneD passes an empty caller).

## Login screen: PAM copy and the helper

- `/etc/pam.d/plasmalogin` is a copy made by `gaze-kde-pam`, and it hides the image's. After an update compare the two **on the running tablet**; the file in /usr proves nothing.
- `plasmalogin-helper` hears SIGTERM only when PAM has answered: `Auth::stop()` then blocks the daemon for 5 s.

## Cameras at the login screen

Until the owner logs in, the login manager's own PipeWire/WirePlumber (user `plasmalogin`) holds the cameras; an ssh login starts the owner's PipeWire, which
then sees no camera and `overdrivectl status` says "missing: rear, front". Not a fault: check `loginctl list-sessions` for a `greeter` before chasing it.

## 2026-12-05 - disk cleanup (claude, from bazzite-reset)
- Raw data moved to `/run/media/system/Hard_Disk/archivio-progetti/surface-overdrive/` (same relative paths). Signing keys now in ~/Claude/_chiavi/surface-overdrive/ (symlinked). Image tar deleted. build/dev-key restored as a link.

## Face unlock (research of 2026-12-07, nothing tried on the tablet)

- Tool: Gaze (github.com/GunduLabs/gaze), in use on the owner's PC since 2026-12-07 (`~/Claude/gaze-face-auth`, 0.6.1, `gaze` + `gaze-kde`,
  `gaze-kde-pam` wires the lock and login screens). Howdy needs Python 3.14 and does not install on Fedora 45.
- Gaze opens physical V4L2 nodes only (docs, configuration guide). RGB `primary` falls back to `libcamerasrc` when the camera needs libcamera.
  For IPU3 infrared the docs describe a bridge: CIO2 stream into a v4l2loopback node plus a root-owned marker file (`ir_source_marker`,
  `ir_source_driver`); their recipe is for the Surface Pro 4. Which pixel formats `ir` accepts was not found: read `crates/gaze-core/src`.
- The Go's IR sensor ov7251 (INT347E) binds to its driver (old chats, 2026-09-30); it was never streamed. linux-surface's wiki lists it as not
  working on the Go. For the Pro 7+ the wiki says the IR LED hangs off the sensor's strobe output and mainline's pattern lights it every other
  frame (and a regulator name mismatch): check both on the Go before relying on either.
- Confirmation: KDE's lock and login screens cannot ask for it; a face match unlocks at once.

### Tried on the tablet (2026-12-07, image 45.20261203.0)

- The infrared sensor **streams**: enable the link `"ov7251 3-0060":0 -> "ipu3-csi2 2":0`, set `Y10_1X10/640x480` on the sensor and both CSI-2 pads,
  capture `ip3y` on `/dev/video2` (stride 832; 25 pixels of 10 bits, little endian, in each 32 bytes). The seat user may do all this without root.
  Controls on the sensor subdevice: exposure (default 504), gain (16-1023). Kernel logs a few `DPHY synchronization error` at start; frames arrive.
  With the driver's defaults the frames are almost black (mean 6 of 255): no IR light.
- Gaze's source has what the Go needs, made for the Surface Pro 4 (`crates/gaze-core/ir-profiles/i2c/surface-pro4-ov7251.toml`): capture node
  `/dev/video42` named `Surface IR Camera` fed by a bridge, marker `/run/surface_ir_bridge_dev` (root-owned; source node, then optionally the
  sink), emitter = register 0x3005 bit 3 of `i2c-INT347E:00` at 0x60, written by gazed through `i2c-dev`. The virtual node must not be writable
  by the seat user (no `uaccess` ACL). Whether the Go's LED is on that bit: `tools/dev/ir_probe.py` (not yet run as root).
- v4l2loopback is not in the Kinoite image.

### Infrared image and LED (2026-12-07)

- With exposure 1700 and gain 255 the IR sensor gives a sharp picture of a face in ordinary room daylight: no illuminator needed there.
- On the Go, sensor register 0x3005=08 with 0x3b81=ff changes nothing (identical frames): the Surface Pro 4 / Pro 7+ recipe does not light
  an LED here, and the earlier +2 levels were ambient light.
- The IR sensor is powered by the TPS68470 PMIC (`i2c-INT3472:05` on `/dev/i2c-2`, shared with the rear sensor and its focus motor). The
  TPS68470 has a flash LED driver with an `S_STROBE` input (TI datasheet SLVSCJ1B: WLEDMAXT 0x2D, WLEDMAXF 0x2F, WLEDC1/2 0x34/0x35, 32.5 mA
  steps, WLEDCTL 0x36). The IR LED is on it: see below.
- From the desktop app's container: `distrobox-host-exec ssh surface ...`.

### Enrollment guide and camera lights (2026-12-08)

- The tablet's screen in Plasma: 1242x828 logical (1800x1200 at 145%). A dialog taller than about 0.9 of that scrolls.
- The white light by the front camera is `/sys/class/leds/INT33BE_00::privacy_led` (on INT3472:02); the kernel lights it while the front camera streams.
  The IR bridge writes it while the IR camera streams (only turns off what it lit). **The kernel refuses the write (EBUSY, seen 2026-12-10)**: the
  v4l2 core takes the LED for the front sensor and disables its sysfs. Lighting it with IR needs a kernel change (e.g. `led_sysfs_enable` from our
  ov5693 patch), not tried; then the bridge's delayed off (2.5 s) must not put out a light the front camera has just taken.
- During enrollment the cameras swap at every pose (front closes, IR takes ~5 frames, front reopens): the front camera's own light goes off and on
  each time, and its first frames after reopening are overexposed. The preview now skips the first 350 ms after a reopen.
- Gaze refuses face elevation while the user has **any** ssh session (`user_remote`), and still prints "Please look at the camera" first.
  `/usr/libexec/overdrive/over-ssh` (pam_exec, in our sudo/polkit block) skips Gaze when the asking program runs under ssh. The agent's ssh
  ControlMaster counts as a session: close it (`ssh -O exit surface`) before the owner tries sudo by face.
- Spectacle: VP9 is software-encoded here and stalls after ~20 s; MP4/H.264 uses VA-API (D-035).
- KWin effects (dimscreen) get EffectWindow: `windowClass` ("name class"), no `resourceClass` (that is the scripting Window). The floating
  keyboard's window is `kwin_wayland kwin_wayland`, screen-sized, skipSwitcher. List windows with a KWin script printing JSON to the user journal.
- KWin rules in /etc/xdg/kwinrulesrc work although the user file says `count=0` (KWin 6.8 lists rules in `Order`). A forced minimum size does nothing
  on a fixed-size dialog (polkit): force a maximum and apply a size. kcmshell6 windows have the page as class (kcm_gaze).
- The system tray's own settings (extraItems, iconSpacing) are in `[Containments][2][Applets][7][General]` of plasma-org.kde.plasma.desktop-appletsrc
  on the owner's tablet; edit with plasmashell stopped. A new QML plasmoid needed a second plasmashell restart to be instantiated.
- KWin's dimscreen effect: the docked keyboard is caught as the input panel (utility, not moveable, skip switcher); the floating one is a layer-shell
  window named after plasma-keyboard and needs its own check (ci/patch_dimscreen.py).
- Qt Quick 3D (qt6-qtquick3d) is in the base image and now installed by name. The head (`ci/gaze/FaceGuide3D.qml`) can be rendered on the PC:
  fedora:45 container with qt6-qtquick3d, qt6-qtdeclarative-devel (the `qml` tool), kf6-kirigami, mesa-dri-drivers, Xvfb; `LIBGL_ALWAYS_SOFTWARE=1
  xvfb-run qml harness.qml`, with `grabToImage`. Change the pose only in the grab's callback, or each picture shows the next pose. Signs found that way:
  negative yaw = face to the screen's left, negative pitch = face up.

### The infrared LED, found and working (2026-12-07, tried on the tablet)

- It is the LED of **channel 2** of the TPS68470 flash driver (address 0x4d on the bus of `i2c-INT3472:05`, REVID reg 0xff = 0x21), triggered by
  the sensor's strobe through `S_STROBE`. Linux configures nothing there (all WLED registers are zero).
- While the sensor streams: PMIC `0x2f=06` (flash max 195 mA), `0x35=06` (channel 2), `0x36=0c` (flash mode, level trigger, enable, channel 1
  disabled); sensor `0x3005=08`, `0x3b81=ff` (every frame), `0x3b8e:0x3b8f` = pulse width in lines (default 0x001a, hardly visible; 0x0118 bright).
  Off: PMIC `0x36`, `0x35`, `0x2f` = 0. The chip cuts any pulse at 37 ms (WLEDTO default), so a stuck strobe cannot leave it on.
- Mean frame level at exposure 504, gain 64: 11 off, 67 with width 0x011a. Torch mode (`0x36=0d` with `0x2d`, `0x35`) also works.
- Gaze's I2C emitter profile only writes 0x3005 and cannot light it: the bridge must drive the LED (`emitter_enabled = false`).
- The desktop app's container has no git: run `git` and `tools/handoff.py` through `distrobox-host-exec`.

### Putting it in the image (2026-12-07)

- The Surface Go's CPU has **no AVX/AVX2**. Gaze 0.6.1's `gazed` exits 78 at start without AVX2 (`crates/gaze-core/src/cpu.rs`), even when pointed at
  Fedora's ONNX Runtime (tried in a container on the tablet). The check exists for their prebuilt runtime only: `ci/patch_gaze.py` accepts
  `GAZE_CPU_ORT_PATH`, which the unit sets to `/usr/lib64/libonnxruntime.so.1`. The Gaze RPM's scriptlet complains about AVX2 at install: expected.
- Gaze's RPM wires the lock screen when installed: the Containerfile takes it back (`gaze-kde-pam disable`); `overdrivectl face on` puts it back.
- v4l2loopback 0.15.1 does not compile on kernel 7.3 (`v4l2_fh_add`); 0.15.4 does.
- In a Containerfile `RUN` with `set -e`, a failing `! command` does **not** stop the build: write `if command; then exit 1; fi`.
  The older rpmfusion and noopenh264 checks are written the weak way.
- Never mount one directory with `:Z` into a second container while the first is using it: it is relabeled and the first gets "Permission denied".
- Tried in a throwaway container on the tablet (2026-12-07): the patched `gazed` 0.6.1 with Fedora's ONNX Runtime 1.26 loads its models and listens on D-Bus,
  no illegal instruction (inference on a face not run). It exits 77 without a TPM; the tablet has `/dev/tpmrm0`.
- `gaze-kde-pam` on copies of the tablet's PAM files: lock screen = a block in `/etc/pam.d/kde-fingerprint`; `disable` leaves the file identical. Login =
  a **copy** of `/usr/lib/pam.d/plasmalogin` in `/etc/pam.d` with Gaze after our PIN line; the face is checked **when the form is submitted** (Plasma Login
  Manager has no up-front biometric service here). The copy would hide later vendor changes: `face refresh` (ExecStartPre of `gazed`) makes it anew.
  `gaze-kde-pam` honors `GAZE_KDE_*` variables for the paths, so it can be tried on copies without root.
- `git push` from the PC (2026-12-07): the credential helper is `gh` from Homebrew, which is no longer installed. The owner installs it and logs in.

### First try by the owner, and the second round (2026-12-07)

- The owner turned it on and enrolled (image 45.20261207.0): Gaze opened `/dev/video42` through the marker and saved templates. Then they set the level to
  "maximum" in Gaze's page: Gaze **ignores templates enrolled under another recognizer** ("re-enroll this face"), so face unlock matched nothing until a new enrollment.
- The LED was not seen during enrollment, and the bridge logged nothing (it only logged failures): the bridge now logs, at each start of the sensor, the frame
  level before and after programming the LED, and writes `/run/overdrive-irbridge.json` (`led`: on, dark or failed).
- Gaze's own settings page rewrites the whole `/etc/gaze/config.toml` (adds `version = 1` and every key). On an ostree tablet a changed `/etc` file keeps the
  owner's copy at updates, so image defaults never reach it: `face.py` sets our keys in place (`set_toml`) on `face on`, and once more at gazed's start when
  `SETTINGS_VERSION` differs from `/etc/gaze/surface-overdrive-settings` (the image does not ship that stamp on purpose).
- Gaze's `rgb = "primary"` means `pipewiresrc`, which a root daemon cannot use; its libcamera fallback takes the first colour camera, possibly the rear one.
  So the front camera is named: `libcamera:\_SB_.PCI0.LNK1`, which needs `libcamerasrc` (our rebuilt `libcamera-gstreamer`, not in Kinoite).
- Gaze levels: low = "or", medium/high = "fallback_on_dark", maximum = "and" (both cameras must match) with ResNet50 + SCRFD-10G, threshold 0.6.
  We use level "custom" = maximum's models and thresholds with "fallback_on_dark" (D-030): both cameras when the front picture is bright enough, the IR camera
  alone when it is below `dark_luma_threshold` or shows no face for 0.5 s.
- The switch lives in Gaze's own KCM, patched at build (`ci/patch_gaze.py kcm`, stage `gazekcm` in the Containerfile, rebuilt against the base's Qt/KF6 and
  installed over the RPM's `kcm_gaze.so`). It runs `overdrivectl face on|off` (pkexec). Gaze's page rewrites the whole config file: our keys are re-applied
  by `face.py` only on a new `SETTINGS_VERSION` or with the switch, so a level picked by the owner in the page stays until then.
- Test install before CI (D-031): a bundle in `/var/tmp/so-deploy/` (binaries built on the PC, KCM built in a fedora:45 container, deploy.sh) that the owner runs
  with sudo; it unlocks /usr (overlay, gone at restart).
- `gaze test` refuses over ssh ("SSH session detected"); `systemd-run --user --pipe --wait gaze test` from the ssh login runs in the user's manager.
- The IR camera for apps: `/dev/video43` "Surface IR Camera" (GREY 640x480). WirePlumber's camera instance runs the V4L2 monitor too (`hardware.video-capture`
  wants `monitor.v4l2` and `monitor.libcamera`); `93-surface-overdrive-ir-camera.conf` names its node `overdrive_ir_camera`.
- **Speed of Gaze's models on the Pentium 4415Y** (`gaze doctor --benchmark` has a 30 s limit and times out with "maximum"; measured 2026-12-08 with
  `busctl --timeout=600 call com.gundulabs.Gaze /com/gundulabs/Gaze com.gundulabs.Gaze Benchmark` as root): detector det_10g 293 ms, det_500m 23 ms;
  recognizer w600k_r50 649 ms, w600k_mbf 51 ms; MiniFASNet 10 ms; IR liveness (FLIR) 19 ms. The large recognizer is the cost.
- **The two cameras cannot stream together (2026-12-08, tried):** with the IR bridge streaming, libcamera's IPU3 handler fails at camera enumeration
  (`Failed to setup link 'ov7251 3-0060'[0] -> 'ipu3-csi2 2'[0]: Device or resource busy`: it disables every CIO2 link) and lists no camera at all. With the
  front camera streaming, starting the IR sensor gives `CSI-2 receiver port 2: DPHY synchronization error` and neither stream delivers frames (both sensors
  hang off the same TPS68470: suspected shared clock or power). So Gaze must use `parallel_capture = "never"`: each enrollment step and each unlock switches
  cameras (IR open ~0.3 s, RGB reopen ~0.4 s plus dark AE frames).
- The front camera's picture comes out of libcamera already mirrored, the IR bridge's not: Gaze mirrors both, so its RGB pose prompts were reversed
  ("turn left" needed the right). A `videoflip video-direction=horiz` after `libcamerasrc` fixes it (test build of gazed, 2026-12-08).
- Never write a file with `open(p, "w").write(f(open(p).read()))`: the "w" truncates before the read. It emptied /etc/gaze/config.toml once (2026-12-08).


## Model bench (2026-12-12, claude, T-29)

Sandbox: `tools/dev/bench/` (Containerfile: Fedora 45 + gazed's runtime libs + onnxruntime-openvino + OpenVINO; `openvino_bench.py`;
`quantize.py`). Run with podman on the tablet, `--network none`, models mounted read-only; gazed's bench mode
(GAZE_SURFACE_BENCH=<dir>, GAZE_SURFACE_THREADS, GAZE_SURFACE_BENCH_EP/_DEVICE; beta patch) times ONNX Runtime.
Median per call, Surface Go (Pentium 4415Y), dummy input:

| model | ORT CPU 4 thr | ORT 2 thr | OpenVINO CPU |
|---|---|---|---|
| det_500m 320 | 22.9 | 24.5 | 28.9 |
| w600k_mbf | 51.4 | 51.0 | 97.0 |
| w600k_mbf int8 QDQ | 79.6 | 77.3 | 76.3 |
| w600k_r50 | 638 | 747 | 594 |
| w600k_r50 int8 QDQ | 459 | 393 | **216** |
| open_closed_eye | 0.3 | 0.4 | 0.5 |

- OpenVINO sees no GPU on the HD 615: Fedora has no OpenCL runtime for Gen9.
- Gaze cannot use Fedora's onnxruntime-openvino as is: loading a model aborts in protobuf ("File already exists in database:
  onnx/onnx-ml.proto", ORT and OpenVINO's ONNX frontend both register it). OpenVINO directly (python/C++) works.
- Dynamic int8 is slower than float (ConvInteger). QDQ needs opset 13 and per-tensor weights (per-channel failed).
- int8 accuracy on real faces is not checked yet: needed before any use.
- Lock screen: kscreenlocker_greet sets QML_DISABLE_DISK_CACHE; forcing a cache (QML_FORCE_DISK_CACHE + QML_DISK_CACHE_PATH) did
  not make its first frame faster (1.16 s vs 1.24 s), and the wallpaper does not matter either (image 1.09-1.24 s, plain 1.07-1.15 s).


### Model bench, second round (2026-12-18, claude): many runs, threads, engines

`tools/dev/bench/run_all.sh` (ORT through gazed's bench mode, 3 repetitions x 1/2/4 threads; ORT library saved from Gaze 0.6.2
to /var/tmp/ovbench/ort on the tablet) and `ov_stats.py` (OpenVINO, 60 runs, 20 for r50). On mains, `balanced` profile.
Repetitions differ by under 2%. Median ms per call:

| model | ORT 1 thr | ORT 2 thr | ORT 4 thr | OV 1 thr | OV 2 thr | OV 4 thr |
|---|---|---|---|---|---|---|
| det_500m 160 | | | | 9.6 | 5.6 | 5.6 |
| det_500m 224 | | | | 18.1 | 9.9 | 9.9 |
| det_500m 256 | | | | 24.9 | 12.9 | 13.1 |
| det_500m 320 | 40.1 | 21.8 | 21.4 | 36.0 | 19.2 | 19.1 |
| det_500m 480 / 640 | | | | 79.8 / 141.6 | 41.7 / 73.7 | 41.7 / 73.0 |
| w600k_mbf | 90.4 | 50.2 | 51.2 | 88.6 | 45.6 | 45.5 |
| w600k_mbf int8 QDQ | 110.6 | 68.0 | 69.6 | 84.7 | 48.6 | 48.5 |
| w600k_r50 | 1467 | 748 | 635-647 | 1161 | 590 | 590 |
| w600k_r50 int8 QDQ | 705 | 398 | 418 | 417 | 216 | 216 |
| open_closed_eye | 0.3 | 0.2 | | 0.4 | 0.3 | 0.3 |

- The Pentium 4415Y has 2 cores / 4 threads: beyond 2 threads nothing is gained (ORT r50 float is the one exception, 635 vs 748).
- flir_ir_liveness fails in both engines with a fixed 128x128 input (its input shape is not square 128: to read from the model).
- Model load: r50 float 2.5 s in ORT, 0.75 s in OpenVINO; int8 models load slower in OpenVINO (1.1-1.8 s, once per gazed start).
- Still open: accuracy (needs a face set, e.g. LFW pairs; no faces of the owner in the repo, ever).

## Model bench (2026-12-12, claude, T-29)

Sandbox: `tools/dev/bench/` (Containerfile: Fedora 45 + gazed's runtime libs + onnxruntime-openvino + OpenVINO; `openvino_bench.py`;
`quantize.py`). Run with podman on the tablet, `--network none`, models mounted read-only; gazed's bench mode
(GAZE_SURFACE_BENCH=<dir>, GAZE_SURFACE_THREADS, GAZE_SURFACE_BENCH_EP/_DEVICE; beta patch) times ONNX Runtime.
Median ms per call, Surface Go (Pentium 4415Y), dummy input:

| model | ORT CPU 4 thr | ORT 2 thr | OpenVINO CPU |
|---|---|---|---|
| det_500m 320 | 22.9 | 24.5 | 28.9 |
| w600k_mbf | 51.4 | 51.0 | 97.0 |
| w600k_mbf int8 QDQ | 79.6 | 77.3 | 76.3 |
| w600k_r50 | 638 | 747 | 594 |
| w600k_r50 int8 QDQ | 459 | 393 | **216** |
| open_closed_eye | 0.3 | 0.4 | 0.5 |

- OpenVINO sees no GPU on the HD 615: Fedora has no OpenCL runtime for Gen9.
- Gaze cannot use Fedora's onnxruntime-openvino as is: loading a model aborts in protobuf ("File already exists in database:
  onnx/onnx-ml.proto"). OpenVINO directly (python/C++) works.
- Dynamic int8 is slower than float (ConvInteger). QDQ needs opset 13 and per-tensor weights (per-channel failed).
- int8 accuracy on real faces is not checked yet: needed before any use.
- Lock screen: kscreenlocker_greet sets QML_DISABLE_DISK_CACHE; forcing a cache (QML_FORCE_DISK_CACHE + QML_DISK_CACHE_PATH) did
  not make its first frame faster (1.16 s vs 1.24 s); the wallpaper does not matter either (image 1.09-1.24 s, plain 1.07-1.15 s).
- Touch: Qt's StartDragDist (kdeglobals [KDE]) is also the tap/drag threshold for touch; 10 was under 2 mm at 145%.

## Recognizer accuracy on LFW (2026-12-19, claude, T-29)

`tools/dev/bench/lfw/`, run on the PC (OpenVINO, det_500m 320 and Gaze's alignment); the tablet gives the same w600k_mbf embeddings (150 faces,
cosine 1.0000). Every pair of the 13 233 photos: 87.3 million of different people, 242 thousand of the same person. "Stranger accepted" / "right person refused":

| model | ms on the tablet | 10-fold | at 0.4 | at 0.5 | at 0.6 |
|---|---|---|---|---|---|
| w600k_mbf | 50 (ORT) | 99.65 % | 1/437k / 0.95 % | 1/856k / 7.3 % | 1/1.3M / 36 % |
| w600k_mbf, detector at 224 | 50 | 99.53 % | 1/406k / 0.91 % | 1/839k / 7.2 % | 1/1.4M / 36 % |
| w600k_mbf int8, noise calibration | 49 (OpenVINO) | 99.48 % | 1/183k / 3.1 % | 1/1.1M / 19 % | 1/2.1M / 60 % |
| w600k_mbf int8, faces, reduced range | not timed | 99.57 % | 1/249k / 2.0 % | 1/919k / 14 % | 1/1.7M / 51 % |
| w600k_r50 | 635 (ORT) | 99.82 % | 1/526k / 0.17 % | 1/746k / 1.1 % | 1/949k / 9.9 % |
| w600k_r50 int8, noise calibration | 216 (OpenVINO) | 99.83 % | 1/586k / 0.29 % | 1/794k / 2.3 % | 1/1.1M / 22 % |

- The floor near 1 in a million is probably wrong labels in LFW and lookalikes: do not read differences there.
- Limits: visible-light press photos of celebrities (years, poses and light apart; the models may have seen some of them in training). Nothing here says how the
  models do on our infrared frames, with the owner, or against a photo: only the live tests do.
- w600k_mbf int8 percentile (32.5 ms in OpenVINO on the tablet) and r50 int8 calibrated on faces (210 ms) were timed, accuracy not measured.
