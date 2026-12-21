# Project status

**Last updated:** 2026-12-21 by claude (tablet crashes: T-36, T-37)
**Phase:** in daily use on the owner's tablet; development goes on in small steps, the owner tests and reports

The image `ghcr.io/ccccri/surface-overdrive:45` is built by CI on every push to `main` and every day; the tablet takes it as a
normal Kinoite update (`sudo rpm-ostree upgrade`, then a restart). What exists is listed in `docs/FEATURES.md`, what changed and
why in `docs/CHANGELOG.md` (newest first, one entry per day, every claim marked as tried on the Surface or not).

## Next step

**Gaze removed (2026-12-18, owner):** main has no face unlock at all (tag `gaze-v1-archive` keeps the old work, incl. the
`beta/enroll-rgb-preview` patch, bench numbers in KNOWLEDGE "Model bench"). On the tablet Gaze was turned off by hand and its data moved aside
(deleted with the owner's yes). Pad size: real causes found and fixed (hidden media controls, hidden prompts at start), lock screen back to landscape 5.3 s -> 0.1 s (wallpaper links); tried in the overlay, next image carries them. Next: the owner upgrades and checks the PIN/pattern;
speed bench round 2 done (KNOWLEDGE); accuracy on LFW waits for the owner's yes to download it; then a model choice, Gaze back on a beta branch,
real unlock and spoofing tests (T-23 anew).
Agent has temporary NOPASSWD sudo on the tablet (`/etc/sudoers.d/90-agent-temp`, owner removes it).

The tablet runs the newest image (45.20261123.0, seen 2026-11-23: keyboard and libcamera `.overdrive1`). Owner: try the keyboard on the lock screen
(`team/USER_STEPS.md` 2) and the camera stall in daylight (3). Agent: T-20(b) start/stop stress and T-07/T-08 on the tablet when the owner is not using it;
otherwise T-17 (patches 0006-0049) and T-12 by reading. **OpenCode is paused (D-028): Claude Code works alone.**

## Where things stand (2026-11-19)

- `main` is at the commit named in the top log entry; CI is green again since the push of 2026-11-21 (the scheduled builds of 11-20 and 11-21 had failed: Fedora's libcamera dropped `Patch01`, fixed).
- **On-screen keyboard** (T-01, done): Plasma's own keyboard rebuilt with our patch (`patches/plasma-keyboard/`), tried on the
  tablet with a virtual finger (typing, menu, extra keys, clipboard, emoji, floating, split, Italian layout, terminal, Firefox).
  Never seen: the lock-screen behaviour, the digits page of the extra row, XWayland apps.
- **Camera sharpening** (T-02): libcamera patch 0049 makes it 11x cheaper (30 ms to 2.7 ms at 2560x1920, byte-identical output,
  tested by a bench). Whether it removes the camera stall of 2026-11-11 is **not tried**.
- **Plasma 6.8.3** is in the image since 2026-11-16: seven of eight of our settings pages were opened and are fine.
- **Beta branch** `beta/auto-brightness` (T-08): automatic brightness from the light sensor; not on `main`.
- The tablet itself: image 45.20261123.0 (2026-11-23), CI green since 2026-11-21.

## Tasks

Status: `[x]` done · `[ ]` to do · `[~]` in progress · `[!]` blocked. Owner: `user`, `agent` (either agent) or a specific agent.
IDs are never reused: refer to them in log entries and commit messages (`git log --grep T-05`).

### Waiting for the user
- [x] T-24 user — ssh key for the tablet restored (2026-12-07).
- [x] T-26 user — Yes (2026-12-07): newest Gaze from its maker's repository, build stops on a mismatch (D-029).
- [~] T-27 user — Update, restart, turn face unlock on, enroll and try it (`team/USER_STEPS.md`). First try 2026-12-07: enrolled with IR only, LED not seen; again after the second round.
- [~] T-29 claude — Face unlock speed. Fast unlock (beta Gaze patch, env GAZE_SURFACE_FAST_UNLOCK=1) works for the owner: 0.4-0.5 s;
      quick relock + scan on the clock screen installed, not yet judged. Bench sandbox: tools/dev/bench (KNOWLEDGE "Model bench").
      Next: accuracy of w600k_r50 int8 on real faces (216 ms in OpenVINO vs 634 ms); spoofing tests with the owner (printed photo, phone).
- [~] T-35 claude — Lock is slow to show (black ~2 s, greeter QML alone 1.2 s; QML cache does not help). Rotation on the lock screen fixed
      (JPEG XL wallpaper decode, 2026-12-18); the slow lock itself still open (check whether the wallpaper decode is part of it).
- [ ] T-30 claude — Admin prompt (polkit) that shows the face or the camera while Gaze looks (owner's idea, 2026-12-10).
- [~] T-31 agent — Spectacle recordings stalled after ~20 s: VP9 in software. MP4/H.264 default shipped (D-035); a whole recording not yet made.
- [ ] T-33 claude — Floating keyboard and windows avoid each other (owner, 2026-12-10); kwinrc has OverlayVirtualKeyboardOnWindows=true for the docked one.
- [ ] T-34 claude — Face-mark styles as mock-ups on a photo of the owner (oval, landmarks, connected points), sent in chat only, never in the repo.
- [ ] T-32 claude — White camera light with the IR camera: the kernel refuses the sysfs write (EBUSY); needs a kernel change (KNOWLEDGE "Enrollment guide").
- [ ] T-28 claude — Bazaar instead of Discover (D-032): Bazaar's look and curated apps, Discover removed, system image updates (and firmware) inside the same app
      if possible (Bazaar is GPL-3, GTK4; system updates today come through Discover's rpm-ostree backend). After face unlock works.
- [x] T-25 user — LED probe run (2026-12-07): the sensor's strobe registers light nothing.
- [~] T-03 user — Update and restart the tablet (done: 45.20261123.0), then try the keyboard, esp. on the lock screen (`team/USER_STEPS.md` 2).
- [ ] T-04 user — Camera stall test in daylight with sharpness above zero (`team/USER_STEPS.md` 3).
- [ ] T-05 user — List of the KDE settings they want as defaults of the image (feature #28 in `docs/FEATURES.md`); nothing to do until they send it.
- [ ] T-06 user — Publish the Firefox voice search extension on addons.mozilla.org (`docs/voice-search-amo.md`).

### To do (agents)
- [~] T-23 claude — Face unlock with Gaze in the image, lock and login screens, password and PIN/pattern kept, off until the owner enables it.
      Infrared is the owner's goal (2026-12-07). Tried on the tablet: bridge feeds Gaze, enrollment (IR). Second round (switch on Gaze's page, RGB+IR custom with IR alone in the dark, LED check,
      IR camera for apps) not tried; test bundle on the tablet. Open: whether the LED lights from the bridge (read `journalctl -u overdrive-irbridge`), libcamerasrc in gazed's sandbox, speed of
      the "maximum" models on the Pentium, the IR liveness model on our frames, unlock on lock and login screens. Later: a health check. `team/KNOWLEDGE.md` "Face unlock".
- [ ] T-07 agent — Look by eye, on the tablet, at the patched parts of Plasma 6.8.3: lock screen, desktop edit hold, Force Quit in the
      task manager, Brightness popup, Discover (the settings pages are done). The CI log says which patches applied (`patched:` / `skipped:` lines).
- [~] T-08 agent — Beta `beta/auto-brightness`: try it by day on the tablet (`overdrivectl brightness auto dry`, then `on`), look at the curve
      against real rooms and at Plasma's idle dimming, add a switch to a settings page, then ask the owner whether it goes to `main`.
- [ ] T-09 agent — Front camera in low light: grain (owner: acceptable for now, do not spend time unless asked).
- [ ] T-10 agent — Keyboard in XWayland apps: they cannot make the keyboard appear (owner: only if cheap).
- [ ] T-11 agent — Lock screen media player look (owner: "later, much later").
- [ ] T-12 agent — Explain why one late frame stops a camera for good instead of costing one frame (libcamera IPU3 pipeline, `Request ... never completed`, then
      `CIO2 buffer underrun`; reproduction `tools/dev/camera_sharp_stall.sh`). Reading and a log-only build are possible without the tablet.
- [ ] T-13 agent — Research tablet features worth building (the owner asked for it on 2026-11-16; not done). Write candidates in `team/CONTEXT.md`
      "Ideas", cheap and useful first; examples already known: automatic brightness (T-08), scan-to-text with the rear camera, pen shortcuts, a
      per-app on-screen keyboard layout, battery care limits if the firmware allows them.
- [ ] T-14 agent — Health monitor: repairs now exist for audio, cameras, NFC, pen battery filter, volume hold. The other checks keep an explanation only, by
      design (what mends them is another image or a restart).
- [ ] T-15 agent — Housekeeping: `RIPRISTINO.md` lists what the reset of 2026-11-02 left (broken symlinks in `build/`, venvs to redo, `build-dal-duplicato/`
      24 GB of capture data on the PC: ask before deleting anything there).
- [ ] T-16 agent — When Fedora ships another `plasma-keyboard` version the patch may stop applying: CI then installs Fedora's stock keyboard and says
      `warning: the keyboard patch does not apply` in the log. Check the log after a Plasma update (`tools/dev/keyboard-dev.sh` rebases it: set `PK_TAG`).
- [ ] T-20 agent — Findings of two OpenCode reviews of libcamera patches 0001/0003/0004/0005 (2026-11-23), none verified on the tablet:
      (a) 0001 `afRescan()` does not reset `localVarUp_/localVarDown_/localBestVar_/localWorse_/localRefineRounds_`, and `retries_` is only reset on a scene
      change, so after two spurious peaks the guard stays false for the session; `afLocalFinish()` sets `ignoreCounter_` but the stable state never honours it.
      (b) 0005 `IPU3Frames::clear()` now clears `frameInfo_`: a buffer completion arriving after `stop()` would hit `find(FrameBuffer*)` -> `LOG(Fatal)` (abort).
      Not shown to happen; check with a start/stop stress on the tablet. (c) 0003 comments are wrong (cg default is 31 not 0; obgrid is 10-bit scale, code clamps to
      255): fix them in a NEW patch or in 0022, which uses those very lines as context (editing 0003 broke the series). Checked and NOT a bug: the unguarded
      `/ refVariance_` in 0001 (a flat reference followed by detail should rescan; 0/0 is NaN, which compares false).
- [~] T-21 claude — Camera on/off storms: every profile switch of TuneD 2.28 on bootc runs rpm-ostree + bootc and remounts the root fs; 50 quick camera
      restarts left the tablet unreachable until forced off (2026-12-03). `camboost` now keeps the hold 20 s after the camera stops (unit-tested). To try on the
      tablet after the next image: open/close a camera quickly, journal must show one hold and one release. Upstream TuneD has no switch to skip the bootc call.
- [~] T-22 claude — Speed: `overdrivectl` loads modules lazily (pen/nfc 0.22 s -> 0.10 s on the tablet), health checks run side by side with commands run once
      per round (status 0.63 s -> 0.37 s, same output). Measured from a copy in /var/tmp; arrives with the next image. Not measured yet: camera app start (needs the
      owner's desktop session), settings pages' load time.
- [~] T-36 claude — Gwenview (Fedora flatpak 26.08.3) segfaults on close (seven core dumps on 2026-12-18): `~WaylandGestures` destroys `m_pinchGesture`, which is never
      initialized when the seat has no `wl_pointer` (touch only; cause from the source and the backtrace, not reproduced under a debugger). Fixed upstream only on master (2cd01141), in no
      release branch. Workaround proposed to the owner, not applied: `flatpak override --user --env=MALLOC_PERTURB_=255 --env=GLIBC_TUNABLES=glibc.malloc.tcache_count=0:glibc.malloc.perturb=255
      org.kde.gwenview` (checked on the tablet with a malloc probe: reused blocks come back zeroed). Drop it once Gwenview has the fix.
- [ ] T-37 agent — Camera app segfault while closing, once (2026-12-18 09:44): `buffer_recycle` in libgstpipewire, reached from the QML video material destroyed by the render thread
      after `shutdown()` set the preview pipeline to NULL on a thread. Release the scene graph's frames before the pipeline goes away; reproduce by opening and closing the app many times.
- [ ] T-17 agent — Read the libcamera patches not yet read line by line (0001 AF scan, 0003 BLC, 0004 CCM, 0005 crash fixes, the LiveProfile reader,
      the rest of 0028).

### Done (recent)
- [x] T-01 claude — On-screen keyboard: Plasma's own plus our additions (2026-11-16/17).
- [x] T-02 claude — libcamera 0049: sharpening in bands and SSE2 (2026-11-17).
- [x] T-18 claude — Two more repair buttons (pen battery filter, volume hold); PySide6 installed by name in the image (Fedora dropped it).
- [x] T-19 claude — Team workflow for Claude Code and OpenCode: `AGENTS.md`, `team/`, `tools/handoff.py` (2026-11-19).

## Unverified assumptions (check before relying on them)

- Face unlock: unlocking itself, the front camera in gazed (libcamerasrc as root, sandboxed), the LED from the bridge, the IR node in PipeWire and the camera app (T-23).

- Patch 0049 removes the camera stall (T-02/T-04). Only the cost of sharpening was measured.
- On the lock screen the keyboard has no clipboard, no Settings and no floating mode: by code and a test of the patch, never seen.
- Plasma's idle dimming appears as a changed brightness that the beta leaves alone (T-08): assumed from the code, not seen.
- The keyboard's digits page (Fn pressed once) was written last and never looked at.

## Risks

- A new Fedora base can break any patch stage; each stage falls back to the stock package and says so in the CI log: read the log after a base bump.
- The tablet can be left on a hand-made overlay that vanishes at restart: after a restart check `rpm -q plasma-keyboard` (must end `.overdrive1`), `python3 -c "import PySide6"`.
- The tablet discharges when left on at night: ask before long tests, and look at the battery (`/sys/class/power_supply/BAT1/capacity`).
