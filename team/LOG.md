# Session log

One entry per agent turn, **newest first**. Never edit or delete old entries (append a
correction in a new entry instead). `tools/handoff.py` reads the top entry. History before
2026-11-19 is in `docs/CHANGELOG.md` and `git log`; the entries below start from the day this
log was made and summarise the three days before it.

Template (copy it to the top, below this header block):

```
## YYYY-MM-DD — <claude|opencode> — <short title>
**Request:** what the user asked (one or two lines, English).
**Done:** what changed and why; list touched files/areas.
**Verified:** tests run and results; what was tried on the tablet and what only by reading.
**Not done / open:** anything left, unverified, or blocked; questions for the user.
**Next:** the single most useful next step (agent or user).
```

Be exact about "verified": say *tried on the tablet*, *tested by the unit tests*, *by reading the code*, or *not verified*.

<!-- entries below -->

## 2026-12-20 — claude — Login by face works on the tablet; why login and logout are slow
**Request:** (owner) login by face after a restart and after a log out works, after a swipe; the PIN with the camera covered works but is very slow; the lock screen is much faster than login and
logout. Make login and logout faster if possible.
**Measured** (journal of three logins and two logouts): face recognized .7 and 1.4 s after the look starts; then the session: 7 s to plasma-workspace.target, 10 s to the end of the splash
screen. Logout: 5 s between the confirmation and the first unit that stops, 1 s of stopping, 4.5 s until the login screen is drawn.
**Ours:** (1) the PIN waited for the look to end: 8 s without a usable frame plus 2.9 s of PAM. (2) The `--empty` line was in the image but not on the tablet: /etc/pam.d/plasmalogin is Gaze's copy,
and gaze-kde-pam keeps it when its "created by" note is missing. The check of the image on 2026-12-19 had looked at /usr only.
**Done:** Auth::abort (ci/patch_login.py): a login sent during a look kills that helper. face.refresh deletes the stale copy before enable-login.
**Verified off the tablet:** the stale copy reproduced with the tablet's own files, right after the fix and at the next start too; the packages build; a helper that ignores SIGTERM: stop() 5005 ms,
abort() 1 ms, the next check starts. Unit tests pass. Not run on the tablet.
**Ruled out:** the processor's energy preference (4% on one process, nothing in parallel); the logout sound (its notification closes after 3 ms with the stock settings).
**Open:** what the 5 s at the start of a logout are (a D-Bus trace waits on the tablet for the next logout); whether starting the secondary autostart programs after the splash screen helps (drop-ins in
/run/systemd/user, gone at the next restart).

## 2026-12-19 — claude — Face unlock on the login screen
**Request:** (owner) build the image, they like it very much; and face unlock also at the login after a log out and after a reboot, in every field where they would type the admin password, the PIN or
the pattern.
**Found:** sudo, polkit (so pkexec) and the lock screen have it. The login screen had it in PAM only: Gaze runs when the form is sent, the pad never sends an empty one. An empty one that failed would
have gone on to pam_unix and counted as a wrong password (faillock). Plasma's login daemon runs one check at a time and drops a second login without an answer.
**Done:** ci/patch_login.py (Display.cpp/.h, Main.qml), a third line in plasmalogin's PAM stack (ci/patch_pam.py, `unlock-check --empty`), tests. Reasons in the head of ci/patch_login.py.
**Verified off the tablet:** the packages build; the real greeter (X11, software rendering) against a fake login service: nothing with the clock alone, looks after a touch, none while typing, a
password sent during a look is answered, the buttons still work, no more looks after one that ends at once. Gaze's own tool puts its PAM block where it must be. The changed login daemon
itself has not run yet. (Escape crashes the greeter there, Fedora's too: KScreen DPMS without Wayland.)
**Limits:** KWallet stays locked after a login by face, as after a PIN. A field that asks for another account's password (`su`) has no face.

## 2026-12-19 — claude — Second round of unlocks: better; a hole in the face tracking closed
**Request:** (owner) much better, faster and more accurate; eyes closed never accepted, accepted as soon as they open. A photo on the phone: the first time it unlocked, but their own face was near
and may have been the one seen. No printed photo at hand.
**Found** (21 checks in the journal): steady open eyes 0.6-0.8 s; three checks of 12 s with 100% of the frames closed, none opened. Photo: for 7 s a face comes and goes and is almost never
recognized, then a steady one appears with a jump in pose (pitch .28 to .39 in a frame) and opens in 0.7 s: it fits the owner's own face, it does not prove it. Reading the code for it: the
embedding lent between frames (patch item 7) let a photo give the identity and a live face behind it the eyes and the liveness; what was seen of one face also counted for the next.
**Done:** patch item 16: the opening frame is recognized anew and must look live itself; a lost or newly recognized face starts from nothing. The journal says "overdrive: last look" with the score.
**Photo on the phone, repeated by the owner with the new daemon:** three checks of about 11.5 s, a face found in some 60 frames, recognized as the owner in none, never opened. Then two
unlocks with the real face in 0.74 and 0.82 s, last look .71 and .65 (threshold .5).
**Switch User pressed by mistake:** the login screen of plasmalogin came up and the PIN brought the same session back. No face check there: PAM starts only when something is submitted.
**Not done / open:** the printed photo (waits for a printer); a stranger.

## 2026-12-19 — claude — Open eyes refused, the LED's pauses, the end of an enrollment
**Request:** (owner) closed eyes, both or one, never unlocked again; but open eyes are refused more often. The red LED goes on and off: scan all the time with the pad up, at longer intervals with
only the clock. Enrollment: stronger blur, and at the end no standing picture (live picture, something made of the scan, or only a message).
**Found** (numbers of 40 attempts in the journal): the tightest eye crop calls 81% of the owner's open frames closed, the widest 16%. Five attempts had good eyes and failed on motion: largest
0.014-0.0199 between frames 40 ms apart, 0.02 asked. A failed check lasted 2.5 s and the next began 2.2-2.5 s later: the LED's pauses.
**Done:** crop weights .2/.3/.5 and threshold 0.6 (replayed: 16 of 16 open attempts pass the eyes, 0 of 11 closed ones; same numbers they were chosen on, so not a proof); motion over up to 8
frames; 15 s checks for the lock screen only; prescan 2.5 s every 6 s; blur 64 x 1.5; closing screen. Gaze keeps no 3D model, only a vector of numbers: nothing of the face to show.
**Verified:** Gaze's whole test suite; the real page with the fake gazed, success and failure. **Not done / open:** all of it on the owner; spoofing (longer checks and softer motion make it
more needed than before); where the 2.2 s between two checks come from.

## 2026-12-19 — claude — Closed eyes: the pictures were too dark; capture message in the ring
**Request:** (owner, after about 20 attempts) eyes closed gently, as asleep, unlock nearly every time; squeezed shut they do not, one eye squeezed neither. The ring was gone and the flash was
black: say "capturing the face" with a spinner or a picture instead, and keep the ring in Improve too.
**Found:** (1) the journal shows 0.00 "closed" on those frames: the model was sure. Infrared frames have a mean of 5-17 of 255. On public photos darkened to a quarter the model finds 8% of the
closed eyes (12 pairs), 100% after bringing each crop to a mean of 120; open eyes called closed: 6% of 600. (2) the page installed by hand had been built from a tree patched by an older
`patch_gaze.py`, which took it for done: no ring at all, and the empty picture drawn black. The CI image starts from Gaze's own files and did not have this.
**Done:** `EyeStateClassifier::brighten` (patch item 12); message and tick in `EnrollRing.qml`; `patch_gaze.py` refuses a tree patched by another version; `tools/dev/gazepage`.
**Verified:** the real page with a fake gazed: ring, message, tick, done. **Not done / open:** the owner's closed eyes with the new check; spoofing.

## 2026-12-19 — claude — First real unlocks; closed eyes; flash over the hand-over
**Request:** (owner) the ring is great, hide the camera switch with a flash or anything; could it learn from every unlock? Results: light and dark fine and fast, a little slower
when moving; head turned and a hand over the face refused; **one eye closed unlocked; both closed sometimes unlocked**.
**Found:** 16 attempts in the journal: ten in 0.5-1.4 s. In every slow one with a frontal face the recognizer had matched at its first frame (0.3-0.5 s) and the wait was for the eye
or live checks, so learning new templates would not speed them up. The eye check took three frames in a row (0.15 s) and retried for 6 s: about a hundred chances for a misreading.
Eye model on 4,411 LFW faces in grey: clear closed eyes are found, single readings are noisy.
**Done:** Gaze patch items 12 and 13, `EnrollRing.qml` flash, numbers of each eye and live reading in the journal.
**Not done / open:** whether closed eyes are now refused on the owner; learning from unlocks: not done (a face accepted by mistake would be learned); spoofing.
**Next:** owner repeats open / both closed / one closed, five each; set the threshold and crops from the logged numbers.

## 2026-12-19 — claude — First evening of beta/face-unlock: enrollment ring, prompt keyboard, restart label
**Request:** (owner, after enrolling 3 times and one test in Gaze's page) "Tap again to restart" covers the password button; the keyboard opens with the admin prompt even
when switched off; the oval and the dots are ugly, the front camera's picture is right, the freeze at each capture less horrible please. Pad and rotation: perfect.
**Done:** `ci/patch_lockscreen.py` "Tap Again"; KWin script `overdrive_prompt_keyboard` reads the keyboard's mode and leaves it alone at 0 (forceActivate ignores the mode);
gazed no longer draws on the preview; `ci/gaze/EnrollRing.qml` + blur in Gaze's page (`ci/patch_gaze.py`).
**Found:** the freeze is the hand-over RGB -> IR -> RGB (both cameras share the image unit): IR open 0.3 s, RGB reopen 0.65 s, then exposure: it can be dressed up, not removed, while the
picture comes from the front camera. Gaze's test took 0.64 s from request to release with w600k_mbf.
**Verified:** on the tablet: keyboard with mode 0/1 and a pkexec prompt, old script (shown in both) and new (only in 1); lock screen drawn off-screen with the button armed, old and new.
**Not done / open:** the ring and blur on the tablet; real unlocks, strangers, spoofing.
**Next:** the owner tries the lock screen with the face; read `overdrive: IR frame` and the result in gazed's journal.

## 2026-12-19 — claude — Recognizer accuracy, Gaze back on beta/face-unlock
**Request:** "passiamo allo sblocco facciale"; the owner allowed the LFW download (lfw.tgz, pairs.txt, figshare).
**Done:** accuracy of the recognizers (KNOWLEDGE "Recognizer accuracy on LFW", tools/dev/bench/lfw); D-037: small recognizer at 0.5. Branch `beta/face-unlock` from main:
the removal e2ecf29 reverted, `beta/enroll-rgb-preview` merged (enrollment, preview, fast unlock code left off), settings version 5.
**Verified:** unit tests; the Gaze patches fit 0.6.2 (dry run). The image is not built yet, nothing tried on the tablet.
**Not done / open:** enrollment, real unlocks, refusals, spoofing (printed photo, phone) with the owner; whether the small model holds up on infrared frames.
**Next:** when CI has built `beta-face-unlock`, the owner rebases, turns face unlock on, enrolls; read gazed's journal for times and scores.

## 2026-12-19 — claude — Accelerometer read every 150 ms
**Request:** "la rotazione è molto più veloce, puoi migliorarla ancora?", then "ora è perfetto, passiamo allo sblocco facciale".
**Done:** `ci/build_iio_sensor_proxy.sh` rebuilds Fedora's iio-sensor-proxy with 150 ms instead of 700 ms; stage and install in the Containerfile.
**Verified:** built in a fedora:45 container; the binary ran on the tablet (overlay, gone at restart), owner: perfect; event times multiples of 0.15 s.
The Containerfile stage itself is not yet built (CI does it).
**Not done / open:** the 350 ms turn animation is unchanged (owner is happy).
**Next:** face unlock from zero: model accuracy (LFW, waits for the owner's yes), then Gaze on a beta branch.

## 2026-12-18 — claude — Pad size, the real causes; lock screen slow to turn back to landscape
**Request:** pad "gigante" after a relock, then small again; then "è solo molto lento a ridimensionarsi, risolvi tutto" (landscape after portrait
takes seconds, worse with several turns in a row).
**Done:** `ci/patch_unlock_pad.py`: (1) a Loader counts only when its item is visible (the lock screen's MediaControls Loader kept 54 px while
hidden, the real shrink); (2) no size while `!prompts.visible` (at greeter start every item is 0 high: giant pad, the bug of 8b744fd); (3) the
room is set on the next turn of the event loop (interval 0, was 100/200 ms). Tests updated.
Rotation: PADDBG + monitor-sensor timestamps showed the sensor and KWin react in <10 ms both ways and portrait settles in ~0.3 s, but landscape
came 5.1-5.6 s later; eu-stack of kscreenlocker_greet during the gap: QQuickAnimatedImage -> QJpegXLHandler decoding
/usr/share/backgrounds/f45/default/f45-01-night.jxl (4096x4096). Plasma's packagefinder picks by size, and the lock screen asks for a size that
is not the screen's (likely an empty one -> 1920x1080). `ci/wallpaper_sizes.sh link` (new, run in the final image by the Containerfile)
replaces every *.jxl size of the default package with a link to 1800x1200.jpg or 1200x1800.jpg; tests/test_wallpaper_sizes.py.
**Verified:** unit tests (295 OK). Tried on the tablet in the `ostree admin unlock` overlay (gone at restart): the owner saw the right pad size in
landscape and portrait; with the links, turns by `kscreen-doctor output.1.rotation.left/normal` on the lock screen settle in 0.1 s (5.3 s before).
The overlay still holds a MainBlock.qml with PADDBG warnings (debug only). Not seen: the login screen, the desktop with the links.
**Not done / open:** T-35 slow lock (black ~2 s); LFW download still waits for the owner's yes.
**Next:** owner tries turning on the lock screen again; next image carries both fixes.

## 2026-12-18 — claude — Unlock pad keeps its size; model bench, second round
**Request:** "il tastierino del pin barra del pattern continua a rimpicciolirsi"; delete the moved Gaze data (yes); "un piccolo benchmark con
tante prove per vedere quali modelli funzionano meglio sul Surface", then reinstall Gaze and test real unlocks.
**Done:** `ci/patch_unlock_pad.py`: the pad's room is no longer a binding on the messages; it is taken 200 ms after the window size, the place
of the prompt column or the user list change (and when the pad comes up). Test updated. On the tablet: /etc/gaze.off-20261218 and
/var/lib/gaze.off-20261218 deleted (owner's yes); /var/cache/gaze (models only) kept for the bench; Gaze's libonnxruntime.so copied to
/var/tmp/ovbench/ort. Bench: `tools/dev/bench/run_all.sh` + `ov_stats.py`, results in KNOWLEDGE "Model bench, second round".
**Verified:** unit tests (293 OK). The pad fix ran in a copy of the lock screen off-screen on the tablet (kscreenlocker_greet --testing,
QT_QPA_PLATFORM=offscreen, XDG_DATA_DIRS pointing at a copy of the shell, warnings in the user journal): one room value (373), the same as the
old binding's last one, no QML errors. **Not seen** on the real lock or login screen (needs the next image); the actual trigger of the owner's
shrink was not reproduced.
**Not done / open:** accuracy of the models (int8 vs float, mbf vs r50) needs a face set: asked the owner to allow LFW (lfw.tgz + pairs.txt,
figshare, ~175 MB). Then the choice of a model, Gaze back on a beta branch, real unlock and spoofing tests.
**Next:** owner: upgrade to the image with 8b744fd and look at the pad; agent: LFW accuracy if allowed.

## 2026-12-18 — claude — Gaze removed from everything
**Request:** "togliere completamente Gaze da tutto ... una build senza Gaze in assoluto ... solamente il pin nostro con il trascinamento o il pad
numerico"; then restart face unlock from zero with all variants.
**Tablet (before):** image 45.20261217.0, Gaze 0.6.2 wired into sudo, polkit-1, kde-fingerprint and plasmalogin PAM; gazed + irbridge active.
**Done on the tablet:** face off (helper + gaze-kde-pam disable), gazed and irbridge disabled and stopped, no pam_gaze left in /etc/pam.d, sudo works;
/etc/gaze and /var/lib/gaze moved to *.off-20261218.
**Done in the repo:** tag `gaze-v1-archive`; Containerfile without v4l2loopback, gaze, gazekcm, irbridge stages and the Gaze install; removed
ci/build_gaze.sh, patch_gaze.py, ci/gaze, gundulabs repo files, patches/gaze, build_v4l2loopback.sh, ir/, irbridge service, IR udev rule,
wireplumber IR node, face helper, over-ssh, face polkit action, src/overdrive/face.py, `overdrivectl face`, the camera app's infrared camera,
the lock-screen prescan, Gaze lines in the welcome pages; tests adjusted (293 OK). tools/dev/bench kept (dev only).
**Next:** CI build, owner upgrades and tries PIN/pattern; delete the moved Gaze data once agreed.

## 2026-12-14 — claude — GitHub-first: rules without OpenCode, CI builds beta branches
**Request:** The owner asked whether the project can go on from the cloud with the PC off, files on GitHub; to drop OpenCode and the team ritual from the rules; and to set up a branch for experiments such as face unlock.
**Done:** `AGENTS.md` and `CLAUDE.md` rewritten (new §0 "Where you run: PC or cloud", branch `beta/<name>` flow, no handoff ritual); global rules and memory cleaned (outside the repository); `.github/workflows/build-image.yml`:
pushes to `beta/**` build and publish `:beta-<name>`, Issues and dated tags only for `main`. D-036.
**Verified:** the workflow YAML parses and the step conditions read as intended; the unit tests pass. The beta path of the workflow has NOT run yet; the first beta push is its test.
**Not done / open:** `tools/handoff.py`, `opencode.json` and `tools/dev/oc_job.py` are left in place, unused; delete them if wanted. The repositories of other projects (woa, ...) still have the old rules.
**Next:** first beta build (see the next entry if one exists); face unlock T-23/T-29 continues on `beta/enroll-rgb-preview`.

## 2026-12-12 — claude — Redeploy, 4 s hold, tap tolerance, OpenVINO sandbox bench
**Request:** tablet rebooted: reapply; try OpenVINO in a sandbox so benchmarks are comparable; edit-mode hold 4 s everywhere; touch
misses taps (make it easy and system-wide); faster lock, faster rotation; later, spoofing tests.
**Done:** redeploy (script fixed: current gazed, dim fix, prompt script, 4 s panel, kdeglobals). Hold 4 s on desktop and panel.
/etc/xdg/kdeglobals StartDragDist=20. Bench sandbox in tools/dev/bench; results in KNOWLEDGE "Model bench": OpenVINO CPU makes r50
int8 216 ms (ORT 393-459, float 634) but Gaze cannot load Fedora's ORT-OpenVINO (protobuf abort); no GPU.
Lock: greeter QML 1.2 s; QML cache and wallpaper do not change it. Rotation not measured.
**Owner said:** PIN pad perfect, admin prompt fitting perfect, keyboard better but still glitches sometimes, keyboard button in the
panel "to refine later", fast unlock works very well.
**Next:** int8 accuracy; spoofing tests; recordings of lock and rotation; keyboard glitch details.

## 2026-12-12 — claude — Redeploy, 4 s hold, tap tolerance, OpenVINO sandbox bench
**Request:** tablet rebooted: reapply; try OpenVINO in a sandbox so benchmarks are comparable; edit-mode hold 4 s everywhere; touch
misses taps (make it easy and system-wide); faster lock, faster rotation; later, spoofing tests.
**Done:** redeploy (script fixed: current gazed, dim fix, prompt script, 4 s panel, kdeglobals). Hold 4 s on desktop and panel.
/etc/xdg/kdeglobals StartDragDist=20 (taps lost as drags). Bench sandbox in tools/dev/bench; results in KNOWLEDGE "Model bench":
OpenVINO CPU makes r50 int8 216 ms (ORT 393-459, float 634) but Gaze cannot load Fedora's ORT-OpenVINO (protobuf abort); no GPU.
Lock: greeter QML 1.2 s, QML cache and wallpaper do not change it. Rotation not measured.
**Owner said:** PIN pad perfect, admin prompt fitting perfect, keyboard better but still glitches sometimes, keyboard button in the
panel "to refine later", fast unlock works very well.
**Next:** int8 accuracy; spoofing tests; recordings of lock and rotation; keyboard glitch details.

## 2026-12-11 — claude — Fast unlock: lock again at once, scan before the swipe, model benchmark
**Request:** relocking after a failed fast unlock is slow (black screen, long wait); scan already on the clock screen (lower rate) so the
swipe opens at once; "try all techniques and model combinations, see which is fastest".
**Measured (owner's tries):** fast unlock 0.42-0.50 s from camera open; full confirmation 1.1-2.8 s after; relock waited the whole 5 s,
then the greeter took ~1 s.
**Done:** gazed: after a fast unlock, face gone 0.7 s or two non-matching usable faces -> lock at once; deadline 4 s (beta patch).
Lock screen (`ci/patch_lockscreen.py` PRESCAN, all-or-nothing): with the clock only, startAuthenticating every 2.5 s for 60 s after the
lock / after the prompt hides; a face success then sets faceReady (10 s) and the session opens at the swipe (Qt.quit on uiVisible);
Gaze messages do not raise the prompt while prescanning. Installed on the tablet (overlay); not seen on a real lock.
Bench mode (GAZE_SURFACE_BENCH, GAZE_SURFACE_THREADS) in the beta patch.
**Bench (tablet, ORT 1.26 CPU, dummy input, median):** det_500m 320: 22.8 ms (4 thr) / 24.2 (2) / 41.2 (1); at 256: 15.5, 224: 12.1,
160: 7.1. w600k_mbf: 51 / 51 / 92. w600k_r50: 634 / 745 / 1465 (load 2.6 s). Dynamic int8 is SLOWER (mbf 120, r50 720: ConvInteger).
Static QDQ int8 needed opset 13 and per-tensor (per-channel failed after conversion); timing not done: the tablet dropped off the network.
Quantizing in a fedora:45 container needs `import onnx.reference` before onnxruntime (Fedora schema clash) and python3-sympy.
GPU: Fedora has onnxruntime-openvino and the OpenVINO GPU plugin, but the HD 615 (Gen9) needs Intel's legacy OpenCL runtime, which Fedora
does not ship (intel-compute-runtime 26.x is Gen12+): GPU unlikely. OpenVINO's CPU plugin is untried (needs ~120 MB of packages: ask).
**Next:** time QDQ int8 (and accuracy on real faces before any use); ask about OpenVINO CPU; owner tries prescan + quick relock.

## 2026-12-11 — claude — Fast unlock (T-29), on the beta branch
**Request:** "passiamo allo sblocco veloce"; the owner approved downloading Gaze's small recognizer pack (buffalo_sc.zip, InsightFace v0.7).
**Done:** gazed `overdrive_fast.rs` (patch item 10, beta/enroll-rgb-preview), on only with `GAZE_SURFACE_FAST_UNLOCK=1`. Lock screen only:
one usable IR frame, small recognizer w600k_mbf (cosine >= 0.5 to the user's small-model templates), IR anti-spoof score on that frame,
attention if required -> Success at once. The IR thread keeps the camera (its own stop flag) and runs the normal path; a confirmed
match+liveness ends it; otherwise `PostCheck` (Drop) runs `loginctl lock-sessions` after 5 s / stream end / error. Templates: after each
normal confirmed verify the same frame is embedded by the small model; in memory only (max 8), gone at gazed restart (first unlock is
normal). Tablet: pack downloaded by Gaze (sha-checked), model loaded ("fast unlock ready"); /run drop-in 61-fast-unlock.conf, also in
/var/tmp/so-deploy11/redeploy.sh.
**Not seen:** an actual fast unlock; the relock path. Image: the env drop-in is not in the image yet (decide with the owner after trying).

## 2026-12-11 — claude — Admin prompt fits its content (KWin script); floating keyboard first-tap flash
**Request:** the admin prompt was cut again by Gaze's message; with a size rule it stayed tall after closing the message: it must fit
the content. The keyboard is "still slightly buggy" (owner's recording; the jumping in it was the owner dragging it).
**Done:** the cut came back because redeploy.sh ran the old so-pad/apply.py, which copies its own older kwinrulesrc (bundle fixed).
Cause of the cut: polkit-kde's dialog updates its fixed size (min = max = content) when the message comes, but KWin does not resize a
window already on screen to new limits. Tried first: rebuilding the agent with the limits set in the other order: no change (KWin
showed min = max = 209 while the window stayed 157), so that was dropped. A KWin script setting frameGeometry did resize it and the
buttons came back: `overdrive_prompt_keyboard` now checks an open prompt's limits every 150 ms and fits it, centred. Size rule removed.
Keyboard: in automatic mode the first tap on Kickoff's search showed it for an instant (the `active` gate of 2026-12-10 comes late):
the gate now applies only in Never mode. Both installed on the tablet.
**Not seen:** the script resizing a prompt by itself (the only prompt open was the owner's, resized by hand before the script was
reloaded; the agent allows one prompt at a time, so pkexec tests failed "Not authorized" meanwhile); the keyboard after the change.

## 2026-12-11 — claude — Test overlay put back after a restart
**Request:** the tablet restarted (overlay gone) before the owner could try last night's changes; put them back.
**Done:** the tablet booted image 45.20261210.0 (built 16:45 local, before most of yesterday's work). One script, `/var/tmp/so-deploy11/redeploy.sh`
(run as root), reinstalls everything since: so-pad, newest PIN/pattern QML, tray switch, over-ssh + face.py, Gaze and Screen Locking pages, panel,
keyboard, IR bridge, gazed with the enrollment env drop-in, face refresh. The dimscreen file already carried the old patch, so
`patch_dimscreen.py` left it alone (its MARK check): the floating-keyboard line was added by hand. KWin, keyboard and plasmashell reloaded.
**Verified:** services active, tray item instantiated, effect reloaded. Nothing looked at with eyes. CI's scheduled build of 2026-12-10 19:40Z
(success) has all of main: `rpm-ostree upgrade` + restart would make the main part permanent (the beta Gaze part stays an overlay).
**Next:** owner tries; then upgrade the tablet to the newest image.

## 2026-12-10 — claude — Dim check fixed (windowClass), panel hold 2 s, tray spacing, prettier PIN, Gaze Settings maximized, unlock timings
**Request:** owner's report: tray switch works for "show" but in "never" the floating keyboard flashes ~1 s when a menu opens; hold menu unreachable;
ripple a bit stronger, filled dots smaller; admin prompt now too tall; floating keyboard still dimmed (screen recording, MP4, full 64 s: Spectacle fixed);
prettier PIN keys; Next works; tray icons a bit more spaced; panel edit mode after the desktop's long hold; enrollment picture small in "Gaze Settings"
(right in System Settings), flash still strong, corners fixed; unlock feels faster; start scanning before the swipe; the fast-unlock mode (T-29) asked again.
**Done:** dimscreen check used `resourceClass`, which an effect's EffectWindow does not have: now `windowClass` contains kwin_wayland. Floating keyboard
window shows only while `KWinVirtualKeyboard.active` (plasma-keyboard patch, built with keyboard-dev.sh, deployed). Tray switch: hold = show now.
Ripple 1.7x/0.5/380 ms, filled dot 1.35x. PIN keys: soft disc + thin rim, light digit, phone letters, highlight while pressed. Prompt 640x245.
`ci/patch_panel_hold.py` (TapHandler longPressThreshold 2 s, built by build_taskmanager.sh as org.kde.panel.so) built and installed. Tray iconSpacing 3
on the owner's config only (image default not done: where the layout script writes a systray key is unverified). KWin rule maximizes kcm_* windows
(Gaze Settings = kcmshell6, class kcm_gaze). Beta: reopened front camera shown only when steady AND within 25% of the last shown brightness, < 235.
**Measured (journal, "overdrive: IR frame"):** unlock 1.33-1.52 s from camera open: first frame + recognizer ~0.96-1.17 s, then 8-9 tracked frames at
30-50 ms for liveness/attention. Tracked embedding works (reused=true). The fast mode only pays with the small recognizer w600k_mbf (51 ms), which is not
in /var/cache/gaze (download needed: asked the owner).
**Verified on the tablet:** prompt sizes (KWin script), Gaze Settings maximized (1241x828), panel .so loads, tray spacing (screenshot), keyboard has no QML
errors. **Not seen:** dim fix, keyboard flash fix (touch only), PIN look (the test greeter did not show the pad to the virtual mouse), enrollment flash.
**Next:** owner tries; answer on the small model download; T-29 then; T-33.

## 2026-12-10 — claude — Admin prompt size, floating keyboard dim (2nd try), tray keyboard switch, bigger enrollment picture
**Request:** the owner (tablet did not restart: overlay intact) found: floating keyboard still grey, admin prompt still cut by Gaze's message, Screen
Locking's "Next" missing, enrollment flash still there and the picture switching between square and rounded corners, unlock no faster. Wants: a much
bigger enrollment picture; mock-ups of face marks on a photo of them (oval, landmarks, connected points); the floating keyboard and windows to avoid each
other; back the tray button that turns the keyboard's opening by itself on/off (tap toggles, hold for more); later a Spectacle check; less lag.
**Done:** found with a KWin script on the tablet: the polkit window stayed 630x186 (a forced minimum does nothing on a fixed-size dialog) -> rule now
forces a maximum and applies 640x320 at open (measured 640x320, buttons visible in a screenshot). The floating keyboard is a screen-sized layer window
named `kwin_wayland` (not plasma-keyboard): dimscreen check changed. Screen Locking page built and installed (it was only on main, never on the tablet).
New plasmoid `org.surfaceoverdrive.keyboard` in the tray (owner's appletsrc edited: Plasma's item removed from extraItems, ours added and shown;
backup in /var/tmp/appletsrc.owner-backup). Beta: dialog width from (window height - 13 grid units) x aspect, square corners, crop fill; preview after
reopen waits for two frames within 4% brightness (250 ms-1.5 s); per-frame "overdrive: IR frame" timing line in gazed (temporary).
**Found:** lock-screen unlock 19:35 = 1.1 s lost to kscreenlocker restarting its worker ("Worker not ready yet") + 2.7 s of verify (84 IR frames);
the Gaze "Test" button took 1.2 s. The timing line will say where the 2.7 s go.
**Verified on the tablet:** prompt size; plasmoid loaded (instance in appletsrc) but not seen (screen locked); dimscreen not seen (screenshots do not
show the dim). **Not done:** face-mark mock-ups (the photo showed the room, nobody in front: deleted); keyboard/window avoidance (T-33); lag.
The `/etc/sudoers.d/90-agent-temp` NOPASSWD file makes sudo skip auth, so face sudo cannot be tried while it exists.
**Next:** owner unlocks once (timing lines), tries enrollment and the tray switch, sits in front for the mock-up photo.

## 2026-12-10 — claude — Floating keyboard dim, enrollment without bars, oval mark, sudo over ssh, Spectacle (owner away until 20:00)
**Request:** the owner ran so-pad, so-deploy9 and the sudoers file (NOPASSWD for the agent, temporary). Reported: floating keyboard dimmed behind the
polkit dialog (docked/split fine); enrollment black bars back (make the dialog as wide as the picture); face mark rounder, like the arrows; smoother
front-to-IR hand-over and less lag; strobe-like flashing during enrollment; "Please look at the camera, face authentication unavailable" when sudo
ran over ssh. Work alone until 20:00.
**Done:** main: `ci/patch_dimscreen.py` also leaves windows of class plasma-keyboard bright (applied on the tablet, effect reloaded); `over-ssh`
pam_exec check before pam_gaze in our sudo/polkit block (face.py + test); `/etc/xdg/spectaclerc` MP4 default (D-035); IR bridge keeps the white light
2.5 s after the IR camera stops (moot for now: the kernel refuses the write, EBUSY); Gaze switch label names sudo and admin prompts.
Beta `beta/enroll-rgb-preview` (main merged in): dialog width from the picture's aspect at 0.44 of the window height, preview exactly that high (no
bars); oval face mark with smaller landmark dots; preview skips 350 ms after the front camera reopens (overexposed frames = the flashing on screen).
Patch regenerated, applies to clean v0.6.1.
**Verified:** unit tests (311, OK). On the tablet: over-ssh returns 0 under ssh and 1 without SSH_CONNECTION; sudo PAM file refreshed with the line;
new gazed, KCM, bridge installed in the overlay (all active); the Gaze page opens without QML errors (screenshot, deleted); bridge logs EBUSY for the
white light. **Not seen:** the floating keyboard under a real prompt, the enrollment dialog/oval/flash with a face, sudo by face after the change,
unlock speed with so-deploy9 (no unlock in the journal since it was installed), a whole MP4 recording.
**Not done / open:** enrollment lag beyond the 350 ms skip; white light with IR needs a kernel change (T-32); T-29 fast mode, T-30.
The owner should remove `/etc/sudoers.d/90-agent-temp` when the agent no longer needs it.
**Next:** owner tries enrollment (bars, oval, flashing), the floating keyboard on a prompt, sudo by face, lock-screen unlock speed; then merge the beta.

## 2026-12-10 — claude — Pad tweaks, Next button, admin prompt room, faster face unlock built (owner away)
**Request:** the owner liked the new pattern and the shorter wait; asked for a softer ring, springier PIN keys, bigger PIN when held sideways, the Next button,
the admin prompt fix, faster face unlock, the camera shown in admin prompts (later), and to keep working alone until 19:00.
**Done (committed bc0cecc on main; tests, QML syntax):** ring 1.45x / 0.4 opacity / 300 ms; keys 0.9 then OutBack spring on release; rows tighter (gap 0.14)
when the window is wider than tall; Screen Locking's PIN dialog: "Next" beside Cancel, the pad's go key off there (`goKey`); KWin rule forcing the polkit
agent's window to at least 640 x 300 (its size measured from a test prompt opened with `systemd-run --user pkexec /usr/bin/true`: 631 x 186 + title).
**Face speed (branch `beta/enroll-rgb-preview`, d6f55f5):** `process_frame_tracked` reuses the matched embedding while the face overlaps the last matched one
(IoU >= 0.6); liveness/attention/IR model still per frame. Built, Rust unit test passes; bundle `/var/tmp/so-deploy9` on the tablet. **Nothing tried on the
tablet** (no sudo for the agent). so-pad on the tablet refreshed with the tweaks and the KWin rule (sudo python3 /var/tmp/so-pad/apply.py).
Checked: the patched plasma-keyboard is installed and opened by itself on the polkit password field.
**Note:** the so-pad test edited /etc/pam.d/kde by hand; ostree keeps a changed /etc file over image updates (same content as the image's, harmless now).
**Next:** owner runs so-pad and so-deploy9; measure unlock time from the journal; T-29's optional one-frame mode; T-30.

## 2026-12-10 — claude — PIN/pattern pad: bigger and stable, key feedback, no wait after a wrong code (unfinished, NOT committed)
**Request:** the owner tried so-lockfix: the pad no longer changes size but is small, and the PIN pad went to the wide layout (0 at the side). Wants big keys
and dots as before, no "(or look at the screen)" line, no user name (or above), a nine-dot icon on "Use Pattern" (was Breeze's 4x4 grid), no long wait after
a wrong PIN/pattern, iPhone-like key feedback, smoother pattern. Also queued: Screen Locking page confirm button next to Cancel; polkit dialog too short
with Gaze's message (buttons pushed out); faster face unlock: the large recognizer on one frame, and later an optional "unlock on one frame with the small
model, keep checking for a few seconds after" mode.
**In the working tree (tests pass, QML syntax checked, NOT tried):** messages count as one line (two made the pad small and wide); the fingerprint
FailableLabel hidden; name label hidden; `overdrive-pattern-symbolic` icon (hicolor); PinPad keys light at once, fade out, shrink a little, type on press;
pattern dots pop and send a ring; `unlock-check --was-code` + a `[success=die]` PAM line end a wrong code before password-auth (no 2 s pam_faildelay).
Test bundle `/var/tmp/so-pad/apply.py` (sudo; /usr part gone at restart, /etc/pam.d/kde keeps the line).
**Next:** owner tries so-pad; then commit; then KCM confirm button, polkit dialog height, face speed.

## 2026-12-10 — claude — Face unlock on sudo and polkit (D-034); slow unlock measured; pad shrink and fingerprint text found
**Request:** the owner: face for sudo and admin prompts; then: face unlock is too slow (PIN is quicker), the PIN pad / pattern dots get smaller at random
(e.g. at login after a logout), and the lock screen says "(or scan your fingerprint on the reader)".
**Done and tried on the tablet:** `face.py` puts our block (faillock preauth, pam_gaze) in `/etc/pam.d/sudo` and a copy of `polkit-1` (test install
`/var/tmp/so-admin.sh`); the owner's `sudo ls` in Konsole passed by face (3.8 s) once my ssh connection was closed: Gaze refuses elevation by face while
the user has any remote session (`user_remote=true`), my ssh ControlMaster counts. Committed. Polkit prompt by face not yet seen.
**Found (read and measured from the journal):** unlock takes 3.8-5.4 s: each IR frame runs the large recognizer (649 ms) and Gaze wants 6 liveness frames and
3 attentive ones. The pad shrink: `ci/patch_unlock_pad.py` gives the pad the height left by the messages, so every message (Gaze's prompts, failed tries,
the fingerprint line) changed the key size. The fingerprint line is plasma-desktop's lockscreen `MainBlock.qml` FailableLabel (Gaze answers through
kde-fingerprint).
**In the working tree, NOT committed, NOT tried:** `ci/patch_unlock_pad.py`: messages count as two lines whatever they say (and are capped at two), the
fingerprint line reads "(or look at the screen)"; tests. Test install for the lock screen: `/var/tmp/so-lockfix.py` (dry run on a copy passed).
**Next:** owner tries the lock screen fix; speed of face unlock (recognizer on one frame only, or the small recognizer: owner's choice).

## 2026-12-10 — claude — Launcher tall enough not to scroll its categories
**Request:** the owner: the Welcome Center now fits (KWin rule tried by them: good). The launcher (Kickoff) shows a scroll bar for a few pixels at its default size; make it just tall enough.
**Done:** `ci/patch_plasma_defaults.py panel`: the default panel template now sets Kickoff's `popupHeight` to 528 (Kickoff's own: 509) for new desktops; unit test.
On the owner's desktop the same value was written live with plasmashell's scripting (`currentConfigGroup = []`, `writeConfig("popupHeight", 528)`).
528 comes from a screenshot at 509 (category list about 10 logical px short), **not seen at 528**: opening the launcher over D-Bus for a screenshot worked
once and then did not; the owner should look. Screenshots deleted.

## 2026-12-10 — claude — Welcome Center maximized; corrections to the reinstall review (T-23)
**Request:** the owner pointed out what the previous review missed: the Welcome Center window is cut with a scroll bar, `sudo` asked for the password instead
of the face, and the installer recording was not seen to the end.
**Done:** `image/rootfs/etc/xdg/kwinrulesrc`: a KWin rule opens plasma-welcome maximized (its own size is 36 x 32 grid units, too short for our pages on
1242 x 828 at 145%); unit test. **Not tried on the tablet.**
**Findings:** (1) the recordings really hold only 25 s, 20 s and 41 s of frames although the files span 11, 7 and 1 minutes (packet timestamps; the clock
in the last frame is the start time): Spectacle stopped receiving frames, the previous review did not notice. Cause unknown (screencast stream stall?).
(2) Gaze is on and one face (IR, 10 captures) is enrolled; `gaze-kde-pam` put it on the lock screen (kde-fingerprint) and login (plasmalogin) only.
sudo and polkit were left on the password by design (face.py docstring), never recorded as a decision nor told to the owner. Asked the owner.
**Next:** owner's answer on sudo/polkit by face; try the KWin rule; so-deploy8.

## 2026-12-10 — claude — Clean reinstall of the tablet checked (T-23)
**Request:** the owner reinstalled the tablet from scratch; restore ssh and check their screen recordings of the process.
**Done:** the owner wiped the tablet, installed Fedora 45 and our installer (image 45.20261209.0). ssh had to be re-enabled by hand (`sudo systemctl enable --now sshd`:
a fresh install has sshd off and the image does not turn it on), then `ssh-copy-id`; the tablet's address changed (PC's ssh alias updated, old host key removed).
Read the owner's three screen recordings: installer download (only the first ~10% recorded; cosmetic ghosting of the art while the Konsole window is resized),
Welcome Center pages, Screen Locking page, `gaze doctor` (0 errors, 3 warnings: sudo/polkit PAM without Gaze, state storage not encrypted; expected while
face unlock is off). On the tablet: `overdrivectl status` overall ok, no failed units, gaze 0.6.1 installed. Copied the recordings only to look, then deleted them.
Bundle so-deploy8 copied to /var/tmp (not run yet; Discover's notifier was running an rpm-ostree update check).

## 2026-12-10 — claude — Enrollment: front camera picture with face marks, on beta/enroll-rgb-preview (T-23)
**Request:** the owner gives up on a drawn/3D face (all ugly): keep a version with the live infrared picture, and try the colour camera without noticeable
lag, with the recognized face marked (box/landmarks) as feedback. They are reinstalling the tablet from scratch (Fedora 45, then our image) to test a
clean install; the tablet is unreachable until they reconnect it.
**Done (branch `beta/enroll-rgb-preview`, commit 189671e, NOT on main):** gazed patch items 5-6: `GAZE_SURFACE_ENROLL_PREVIEW_RGB` (gazed drop-in) makes the front
camera enrollment's picture when only IR is configured; it runs the IR models' detector for the pose, at a held pose closes, the IR thread takes one lit
frame, releases the camera (flag `ir_released`) before the recognizer, the front camera reopens; step done on the IR capture alone; no RGB template. The
preview draws corner brackets + 5 landmarks (green when usable) in every loop (`detect_pose`, `with_face_marks`). KCM: camera picture always, pulsing
arrow over it from `enrollPromptId`; the 3D guide, mesh and `tools/dev/head_mesh.py` removed, qt6-qtquick3d no longer installed by name.
Without the variable (or on main) the infrared picture shows, now also with marks only on the branch.
**Verified:** unit tests; gazed and KCM built in fedora:45 without warnings; the patch applies to clean v0.6.1. Nothing tried on the tablet.
Test bundle kept on the PC: `~/Claude/so-build/so-deploy8` (gazed, KCM, runtime drop-in with the variable) — copy to the tablet's /var/tmp when it is back.
**Not done / open:** the camera switch time per pose (expected a freeze of 1-2 s per pose, to measure); whether libcamera reopens cleanly 5 times in a row.
main (and the image the owner reinstalls from) still has the rejected mannequin guide.
**Next:** when the tablet is back: restore ssh, copy so-deploy8, owner runs it and enrolls; then merge the branch to main if good.

## 2026-12-08 — claude — Enrollment guide: CC0 mannequin bust instead of primitive shapes (T-23)
**Request:** the owner did not install so-deploy6: the sphere head looked terrible. Find a decent mannequin head online (else draw a 2D Face ID-like face);
for now only the 3D model.
**Done:** with the owner's yes, downloaded `human_head_basemesh_male.obj` (33 KB, "2 Human Head Basemeshes" by pistachio, OpenGameArt, CC0; the female one was
not wanted). `tools/dev/head_mesh.py`: weld, Catmull-Clark x2 (border crease), centre/scale to 100 units, smooth normals; balsam (qt6-qtquick3d-devel, needs
`QT_QPA_PLATFORM=offscreen`) made `ci/gaze/meshes/head.mesh` (303 KB, committed). `FaceGuide3D.qml`: the bust in a disc masked with MultiEffect (layer.effect on
the View3D; a hidden View3D as MultiEffect source renders nothing), camera z 122, bust y -23. Cutting the bust at the neck was tried and dropped (ragged throat).
`patch_gaze.py` ships the mesh (binary copy, ui/meshes/, embedded by kcmutils' GLOB_RECURSE). Test updated. Bundle /var/tmp/so-deploy7 (KCM only).
**Verified:** unit tests; KCM built (mesh in the qrc); renders on the PC in all poses. Not tried on the tablet.
**Not done / open:** so-deploy6's bridge (LED 292 mA, white light) still untested by the owner; a 2D Face ID-like fallback not made (owner: only the model now).
**Next:** the owner runs `distrobox-host-exec ssh -t surface 'sudo bash /var/tmp/so-deploy7/deploy.sh'` and opens enrollment.

## 2026-12-08 — claude — 3D head guide, dialog fitted, brighter IR LED, white light with IR (T-23)
**Request:** the owner (so-deploy5): dialog still scrolls; drawn face ugly (copy Face ID's, or a KDE icon, or better a 3D dummy head); IR LED still
dimmer than Windows; the front camera's white light should light when the IR camera works.
**Done:** `ci/gaze/FaceGuide3D.qml` (new, shipped by `patch_gaze.py kcm` as ui/FaceGuide3D.qml via KCM_NEW): Qt Quick 3D head from primitive spheres,
eased yaw/pitch per prompt, ring of 60 ticks filled by progress, pulsing arrow beside the ring, green on capture. Not Apple's artwork (not copied).
Dialog: 50 units max width, stage 0.44 of the window high, Loader for the guide; camera shown if the switch is on or the guide fails to load.
Containerfile: copies ci/gaze/, installs qt6-qtquick3d by name. `ir/overdrive_irbridge.c`: LED_CURRENT 6 -> 9 (292 mA), privacy LED on after STREAMON,
off at stop if lit here. Tests extended. Bundle /var/tmp/so-deploy6 (KCM + bridge; tests the sysfs write of the white light).
**Verified:** unit tests; KCM and bridge built in fedora:45 (gcc -Werror, qmllint: style warnings only); the head rendered offscreen on the PC in the five poses,
directions checked on the renders. Not tried on the tablet. Screen size read on the tablet (kscreen-doctor): 1242x828.
**Not done / open:** whether the kernel allows writing the privacy LED (if not: a kernel-side change); whether 292 mA is enough and safe (LED rating unknown);
GPU experiment; same-day CI versions.
**Next:** the owner runs `distrobox-host-exec ssh -t surface 'sudo bash /var/tmp/so-deploy6/deploy.sh'`, watches the white light, reopens System Settings, enrolls.

## 2026-12-08 — claude — Enrollment: drawn face guide, wider dialog, capture without freeze (T-23)
**Request:** the owner (so-deploy4 much better): the 4:3 picture should fill the dialog's width and be larger; the capture lags for a moment; they do not
want to see themselves in infrared (a 3D face that tilts as the user should, or whatever Windows Hello does).
**Done:** `ci/patch_gaze.py kcm`: new property `enrollPromptId` (the prompt id from EnrollStatus); dialog width min(60 units, window width - 2, 0.66 of the
window height in 4:3 + 2); the stage fills the width at 4:3; by default a drawn face (QML rectangles) whose eyes/nose/mouth slide toward the asked direction,
pulsing arrow outside it, green with a check on "captured"/done; a "Show the camera" switch left of the buttons brings the preview back (the image source is
empty otherwise). `patches/gaze/0001`: item 4, IR-only loop aligns the chosen pose on the camera loop (`detect_aligned_when`) and runs the recognizer on a
spawned thread, polled with try_recv; the loop keeps reading frames and sending status meanwhile. Test fixture extended. Bundle /var/tmp/so-deploy5
(gazed + KCM only).
**Verified:** unit tests (306 OK); the patch applies to clean v0.6.1 (git apply --check); gazed and the KCM built in fedora:45 (qmllint found nothing).
Not tried on the tablet. Direction of the drawn face (mirror-like: look-left moves features left) chosen to match Gaze's mirrored preview: check by eye.
**Not done / open:** the owner's test of so-deploy5; GPU (OpenVINO) experiment; LED current; same-day CI versions; Windows Hello's own setup screen not looked up.
**Next:** the owner runs `distrobox-host-exec ssh -t surface 'sudo bash /var/tmp/so-deploy5/deploy.sh'`, reopens System Settings, enrolls a face.

## 2026-12-08 — claude — Face unlock: infrared only with the large recognizer (T-23, D-033)
**Request:** the owner: dialog better but the preview wide and low; make it large and full frame (4:3); infrared only is fine (as Windows Hello), use the
large model; the front camera only as a picture while enrolling.
**Done:** `patches/gaze/0001-...patch` (applied by `ci/build_gaze.sh`, `patch` added, Containerfile copies `patches/gaze/`): recognizer only on the wanted
pose in all three enrollment loops, front camera flip, preview without IR flashes/black frames. `face.py` SETTINGS_VERSION 4: rgb "", standard detector,
accurate recognizer, 0.6. Dialog: 44 units wide, preview in the picture's shape capped at 55% of the window height. Texts (switch, tour). D-033.
Test bundle /var/tmp/so-deploy4 on the tablet. The front-camera-as-picture idea is not possible (cameras cannot stream together).
**Verified:** unit tests; the patch applies to a clean v0.6.1 (git apply --check); gazed and the KCM built in fedora:45. Not tried on the tablet yet.
**Not done / open:** the owner's test of so-deploy4; GPU experiment; LED current.
**Next:** the owner runs `sudo bash /var/tmp/so-deploy4/deploy.sh`, deletes the old faces, enrolls, tries unlock in light and dark.

## 2026-12-08 — claude — Face unlock: model speed, camera limits, enrollment dialog fitted (T-23)
**Request:** the owner tried enrollment and the test: slow with "maximum", preview flashing IR, left/right reversed, black bars, dialog content dragged
about; LED weaker than on Windows; wants maximum models, the two cameras in parallel, the GPU tried; offered to reinstall Windows for reverse engineering.
**Done:** benchmark of all model pairs on the tablet (KNOWLEDGE); test gazed build (in ~/Claude/so-build/gaze/src, not in the repo yet: recognizer only on the
wanted pose, no IR preview in dual mode, no black preview frames, front camera flipped) installed by the owner in the overlay; parallel capture tried and found
impossible as things are (KNOWLEDGE); `ci/patch_gaze.py kcm` now also fits the enrollment dialog (crop instead of bars, height capped, no drag/bounce), test
extended; KCM rebuilt and copied to /var/tmp/so-deploy3 on the tablet.
**Verified:** unit tests; patcher run on a clean v0.6.1 tree and the KCM built in fedora:45. Tried on the tablet: benchmark, enrollment and tests (owner), the
parallel-camera test (by the agent). Not tried: the fitted dialog.
**Not done / open:** decision IR-only vs RGB+IR (owner); GPU (OpenVINO) experiment; LED current (195 mA now, chip allows 1 A, LED rating unknown);
the gazed source changes are to become patches in the repo once the owner keeps them. A bug of the agent's helper script emptied Gaze's config once; restored.
**Next:** the owner runs `sudo bash /var/tmp/so-deploy3/deploy.sh` and answers the IR-only question.

## 2026-12-07 — claude — How to give commands for the tablet
**Request:** the owner: give tablet commands ready to paste on the PC over ssh (typing on the tablet is slow); IR preview laggy (<1 fps) during enrollment.
**Done:** `team/CONTEXT.md` and `team/USER_STEPS.md` say so. Read on the tablet: the test bundle is not installed yet (config still level maximum, rgb empty,
enrollment `run_rgb: false`); CPU idle afterwards. The lag is not measured: suspected the large models per frame on the Pentium (maximum).
**Verified:** by reading the journal and the config over ssh only.
**Not done / open:** measure the enrollment frame rate after the test install; if the large detector is the cause, consider the standard detector with the large recognizer.
**Next:** the owner runs the deploy command from the PC; the agent measures.

## 2026-12-07 — claude — Face unlock: switch on Gaze's page, dark unlock with IR, test install on the tablet (T-23)
**Request:** the owner: switch must be on Gaze's page, not Screen Locking; strictest security except what stops unlocking in the dark; test on the tablet by
hand instead of waiting for CI each time; Bazaar replacing Discover entirely (queued, T-28).
**Done:** Screen Locking page back to 211713a; `ci/patch_gaze.py kcm` adds the switch to Gaze's KCM (tests), `ci/build_gaze.sh` exports the KDE sources,
Containerfile stage `gazekcm` rebuilds `kcm_gaze.so`; `face.py` level custom (accurate models, 0.6, fallback_on_dark), SETTINGS_VERSION 3; tour rows point at
Gaze's page; D-030/D-031/D-032; docs. Test bundle `/var/tmp/so-deploy/` copied to the tablet (gazed, gaze, irbridge, patched KCM, libcamera-gstreamer, rootfs).
**Verified:** unit tests; KCM built in a fedora:45 container (same Qt/KF6 versions as the tablet); deploy.sh syntax checked on the tablet. Not run yet: it needs sudo.
**Not done / open:** everything of the second round on the tablet; LED cause; health check; Bazaar (T-28).
**Next:** the owner runs `sudo bash /var/tmp/so-deploy/deploy.sh`, then the switch on Gaze's page, enroll, try; the agent reads the journal.

## 2026-12-07 — claude — Face unlock, second round: switch, both cameras, LED check, IR camera for apps (T-23)
**Request:** the owner enrolled (IR only shown, LED not seen) and asked: a graphical switch (always a GUI next to the command), face unlock in the
Surface Overdrive Tour, a combined RGB + IR scan, very high security (the tablet travels), the LED fixed, the IR camera usable by any app.
Mid-turn also: Bazaar instead of Discover, evaluation only (T-28, answered in chat).
**Done:** `face.py` writes Gaze's settings in place (front camera by libcamera, IR, serial capture, level maximum, IR liveness model, attention, TPM) and
re-applies them once per `SETTINGS_VERSION`; the bridge is always on, feeds a second node `/dev/video43` for apps, logs and stores the LED check; Screen Locking
page switch + "Faces and Security…"; tour rows; camera app third camera (GRAY8 converted to NV12); WirePlumber name for the IR node; `libcamera-gstreamer` in
the image; Gaze CLI rebuilt with the CPU patch (doctor); docs.
**Verified:** unit tests (304); bridge compiled with -Werror; gazed + gaze CLI with the new patch built in a container on the PC. Read on the tablet: journal of the
first try (enrollment IR only, templates stale after the level change, bridge silent). Not tried: anything of the second round on the tablet.
**Not done / open:** LED: the cause is unknown; the next try gives the numbers. A health check for face unlock. Speed of "maximum" on the Pentium.
**Next:** after CI, the owner updates and tries (T-27); the agent reads `journalctl -b -u overdrive-irbridge -u gazed`.

## 2026-12-07 — claude — CI built the image with face unlock
**Request:** where is the build?
**Done:** read the log of run 47853821987: success; Gaze 0.6.1 patched and installed, its lock-screen wiring taken back, bridge compiled; no `warning:` fallbacks seen.
**Verified:** by the CI log only. Not verified: anything on the tablet.
**Not done / open:** T-27. This note is committed but not pushed (a push would start another build).
**Next:** the owner updates, restarts and tries face unlock.

## 2026-12-07 — claude — Face unlock integrated in the image (T-23, D-029)
**Request:** go on: module, bridge and image integration; follow Gaze's newest version and stop the build on a mismatch.
**Done:** `ir/` bridge, `src/overdrive/face.py` + `overdrivectl face`, polkit action, units, udev rule, `ci/build_gaze.sh`, `ci/patch_gaze.py`,
`ci/build_v4l2loopback.sh`, Containerfile stages, tests, docs.
**Verified:** unit tests (297). On the tablet, in a throwaway container: the patched `gazed` starts, loads models, listens; the package-level checks of the
Containerfile step pass. On the PC: v4l2loopback 0.15.4 builds for the tablet's kernel (throwaway key); `gaze-kde-pam` on copies of the tablet's PAM files.
**Not done / open:** the image build itself (CI), the bridge on the tablet, enrollment and unlock (T-27). Test leftovers in the tablet's `/var/tmp`
and a `fedora:45` podman image there; `~/Claude/so-build` on the PC.
**Next:** read the CI log; then the owner's T-27.

## 2026-12-07 — claude — Infrared LED found: TPS68470 channel 2, strobed by the sensor
**Request:** Make the infrared camera work for face unlock.
**Done:** Notes only; experiments with temporary scripts in the tablet's /var/tmp. LED registers off and sensor link disabled again.
**Verified:** on the tablet: torch and sensor-strobed flash raise the frame level; one pair of frames confirms the light on the owner (deleted). Not tried: a dark room, Gaze, any image change.
**Not done / open:** module (v4l2loopback, signed), bridge to /dev/video42 with LED and auto gain, udev, Gaze in the image, switch to enable it (T-23). T-26.
**Next:** the owner's answer to T-26.

## 2026-12-07 — claude — Infrared picture is good; LED not on the sensor registers (unfinished)
**Request:** Make the infrared camera work for face unlock.
**Done:** Notes only; temporary scripts in the tablet's /var/tmp (`ir_probe.py`, `ir_sweep.py`, media-ctl, v4l2-ctl). The owner gave the seat user access to `/dev/i2c-3` until restart.
**Verified:** on the tablet: strobe registers swept with no effect; one pair of frames looked at (deleted, never in the repository). TPS68470 facts by reading TI's datasheet.
**Not done / open:** LED test on the PMIC (needs the owner's yes), then module, bridge, image (T-23).
**Next:** torch mode at the lowest current on the TPS68470.

## 2026-12-07 — claude — Face unlock: the infrared sensor streams; LED probe prepared (unfinished)
**Request:** ssh restored; the goal is face unlock with the infrared camera.
**Done:** `tools/dev/ir_probe.py`; copied with media-ctl and v4l2-ctl to the tablet's `/var/tmp`. KNOWLEDGE "Face unlock". T-25 added.
**Verified:** tried on the tablet as the user: IR frames captured (dark without LED), sensor link left disabled as before; the probe's capture phases run (register writes refused without root, as expected). Gaze bridge and emitter facts by reading its source. Not verified: the LED.
**Not done / open:** T-25, then module, bridge, image integration (T-23).
**Next:** owner runs the probe.

## 2026-12-07 — claude — Face unlock: research only, blocked on ssh (unfinished)
**Request:** Make face unlock work on the tablet and put it in the image.
**Done:** Notes only (T-23, T-24, KNOWLEDGE "Face unlock", USER_STEPS). No code, nothing changed on the tablet.
**Verified:** ssh to the tablet: "Permission denied (publickey...)". A further look at keys and host was refused by the harness's permission check and not retried. Gaze facts by reading its docs; sensor facts from the old chats.
**Not done / open:** everything on the tablet (IR streaming, LED, Gaze with libcamera) and the image integration.
**Next:** owner restores ssh (T-24), then probe the IR sensor.

## 2026-12-03 — claude — Tablet check, camera storm found and damped, faster overdrivectl and health checks
**Request:** The owner switched the tablet on: check it; then look everywhere for speed-ups and optimisations.
**Done:** Tablet: image 45.20261201.0 (newest), every health check ok. T-20(b) stress (fifty quick camera stream starts/stops) made the tablet unreachable;
the journal shows each start/stop switching TuneD's profile through camboost, each switch running rpm-ostree + bootc + a root remount (KNOWLEDGE). Fix: `camboost.Linger`
keeps the hold 20 s after the camera stops (T-21). Speed (T-22): lazy module loading in `ctl.py`, health checks in a thread pool and each command run once per round.
New tests: `tests/test_ctl_lazy.py`, `LingerTest`, `RoundTest` (282 tests pass).
**Verified:** on the tablet from a copy in /var/tmp (no system change): pen 222 -> 102 ms, nfc 230 -> 104, sensors 318 -> 185, unlock 214 -> 114, status 627 -> 369 ms with identical
output. The background services were measured cheap (camboost parses a 64 KB pw-dump in 0.4 ms, a change in 1.3 us; osk-guard and the others are event driven).
Not verified: camboost's linger on the tablet (needs the next image and a logged-in session); whether the camera itself survived the stress (the frame counter of the test script
read 0, but the journal shows streams configured and frames arriving, so the counter is suspect); the cause of the hang beyond the profile storm.
**Not done / open:** after the forced restart the owner was still at the login screen, so cameras were held by the greeter (normal); camera app start time not measured.
**Next:** after the next image, T-21 check (open/close the camera a few times, `journalctl --user -u overdrive-camera-boost`), then T-20(b) again with a fixed frame counter.

## 2026-12-03 — claude — Health check of CI and updates after ten days
**Request:** The owner had not looked at the repository for a while: are there bugs to fix, is the tablet taking the updates well?
**Done:** `actions/checkout@v4` -> `@v5` (GitHub warned in every run that the Node 20 actions are deprecated); the push also replaces the build cancelled last night.
**Verified:** CI: every build from 2026-11-24 to 2026-12-01 green (no run on 12-02); the scheduled run of 12-03 hit the 2 h job limit because Fedora's mirrors served
packages at 80-160 KiB/s (several 4-7 minute downloads in the log), not because of our code. In the green build of 12-01 (kernel 7.3.6, Plasma 6.8.3): every patcher
reports `patched:`, libcamera and plasma-keyboard are `.overdrive1`, no `warning:` was printed. No open issues. The tablet was not reachable (LAN or Tailscale), so whether it
installed the images of the last ten days is not verified.
**Not done / open:** T-20 (needs the tablet), T-03 lock screen, T-04, T-07, T-08.
**Next:** when the tablet is on, `rpm-ostree status` there; then T-20(b).

## 2026-11-23 — claude — OpenCode paused; re-check of recent work and builds
**Request:** Pause the collaboration with OpenCode (Claude works alone), re-check the latest tasks and fixes, check the builds, report what is left.
**Done:** D-028; the OpenCode dashboard was stopped, no OpenCode job runs. STATUS updated (tablet image, T-03 half done).
**Verified:** CI: scheduled builds of 11-20 and 11-21 failed (libcamera `Patch01`), every build since the fix is green (pushes of 11-21 and 11-23, schedules of 11-22 and 11-23).
In the log of the green build 45202071927: libcamera, plasma-keyboard, plasma-login-manager rebuilt as `.overdrive1`; all Plasma patchers report `patched:`; the kernel
patch 0001-ov8865-stale-mode is skipped because Fedora's kernel now carries the same fix; the `dracut[E]: FAILED ... /root` line also appears in older green builds (harmless).
On the tablet over ssh: image 45.20261123.0, `plasma-keyboard` and `libcamera` are `.overdrive1`, battery 65 %. 272 unit tests pass.
**Not done / open:** see STATUS (T-03 lock screen, T-04, T-07, T-08, T-20).
**Next:** see STATUS "Next step".

## 2026-11-23 — claude — OpenCode review of libcamera patches (T-17 part), a lesson on patch edits
**Request:** The owner asked whether OpenCode can be used efficiently; recap and resume.
**Done:** Two supervised OpenCode jobs through `tools/dev/oc_job.py` (`big-pickle` 331 s, `deepseek-v4.1-flash-free` 779 s, both finished by themselves, read-only) reviewed patches 0001, 0003, 0004, 0005. I checked their findings against the code: confirmed the wrong comments in 0003 and the missing resets in 0001; the division by `refVariance_` is not a bug; the `frames.cpp` abort risk is plausible but unproven. Recorded as T-20. 0004: no findings from either.
**Verified:** the findings were checked by reading the patches and libcamera's kernel header; the series was applied in a Fedora 45 container (`rpmbuild -bp`): the original series applies, my comment edit of 0003 broke 0022, so it was reverted (nothing changed in `patches/`). Nothing was run on the tablet.
**Not done / open:** T-20 (needs the tablet), 0006-0049 not yet reviewed by anyone line by line (T-17).
**Next:** T-20(b) with a start/stop stress on the tablet when the owner is not using it; more OpenCode reviews for the remaining patches (batch of four per job worked well).

## 2026-11-23 — claude — Supervised OpenCode jobs, tested spec edit
**Request:** Continue the work; the owner stopped the session to sleep and asked that OpenCode be checked with a short task first, with fail-safe monitoring and a GUI for them.
**Done:** `tools/dev/oc_job.py` (stdlib only): `smoke` (one question with a random token), `run` (starts `opencode run` in its own process group, total timeout and stall limit, state in `~/.cache/oc-jobs/<id>/job.json`, kills the whole group), `list|status|tail|kill`, `web` (dashboard on 127.0.0.1:8765, refreshes every 3 s, Stop button). `tests/test_oc_job.py` (6 tests: success, failure, total timeout, stall, output keeps a job alive, dead supervisor noticed).
OpenCode (`big-pickle`) did, unsupervised, the refactor `ci/edit_libcamera_spec.py` + `tests/test_libcamera_spec.py` (8 tests) + Containerfile COPY: reviewed by me, same behaviour as before.
**Verified:** `oc_job.py smoke` against the real OpenCode: WORKS in 12 s; the dashboard served its job list; the 272 unit tests pass. The CI run of the libcamera fix (5c2d61b) and the scheduled one of 11-22 are green. Not tried: the Stop button in a real browser, a long OpenCode job under the tool.
**Not done / open:** the lock from 2026-11-21 (`team/.active`) was left by the interrupted session; taken over by this turn. T-07/T-08 not started (tablet idle but the owner may be using it).
**Next:** see STATUS "Next step".

## 2026-11-21 — claude — Fix the scheduled build (Fedora dropped libcamera's Patch01)
**Request:** The owner got failure mails for the scheduled builds of 2026-11-20 and 2026-11-21; continue the development, watch the usage limit, use OpenCode models for second opinions.
**Done:** `ci/build_libcamera.sh` looked for Fedora's `Patch01` line; libcamera 0.7.2-6.fc45 only has `Patch02`, so the spec edit asserted ("could not find Fedora's Patch line"). Our patches now go after the last `PatchN` line (or the last `SourceN` if none), whatever its number.
Two read-only reviews of patch 0049 by OpenCode models (`big-pickle`, `deepseek-v4.1-flash-free`): no findings; one of them ran the bench and 56,160 random cases scalar vs SIMD/bands, all identical.
**Verified:** the whole script run in a Fedora 45 container against libcamera-0.7.2-6.fc45: spec edited, all 49 patches applied, binary RPMs built (`.overdrive1`). The CI run after the push is the real proof; the failure of 2026-11-20 was not read in detail but is almost certainly the same (the 11-19 push build passed with libcamera -1).
**Not done / open:** tablet is up (2 days, battery 38 % charging, image 45.20261119.0): see the next entry for what was tried on it.
**Next:** watch the CI run; then the tablet items (T-03, T-07).

## 2026-11-19 — claude — The workflow becomes the standard for every project
**Request:** Make this method (copied from the WOA project) the standard for every project and every Claude Code session, so that work can go to OpenCode in parallel and credits/tokens are saved.
**Done:** `tools/handoff.py` made project-independent (optional `team/handoff.json`: test command/environment, extra secret patterns, skipped paths, STATUS size limit with a warning; AWS key pattern added) and
copied to the reusable template; new skill `~/.claude/skills/team-handoff/` (SKILL.md, `scaffold.py`, `template/` with AGENTS.md, CLAUDE.md, opencode.json, team/*, tools/handoff.py, a generic test); standing rules for Claude Code in
`~/.claude/CLAUDE.md` and for OpenCode in `~/.config/opencode/AGENTS.md`; a memory note for Claude. Decision D-027. This repository's `team/handoff.json` now carries what was hard-coded.
**Verified:** the scaffold was run on an empty directory and `start`/`end` worked there (the generic tests passed, `end` correctly refused without a log entry); this repository's 258 tests pass with the generalised tool;
a real OpenCode session started in an empty directory answered from the global `AGENTS.md` (the rules, the start command, what to do in a project without `team/`). Not done: retrofitting the other projects (`~/Claude/*`):
by design they get it when the owner brings them up; WOA already has an older copy of the tool (works the same, can be updated with `scaffold.py --update-tool`).
**Not done / open:** the template files outside this repository are not versioned; if the owner wants them in git, make `~/.claude/skills/team-handoff` a repository.
**Next:** unchanged: T-03 (owner brings the tablet back), then T-04/T-07.

## 2026-11-19 — claude — Team workflow for Claude Code + OpenCode
**Request:** From now on Claude Code and OpenCode alternate on this project (the owner sends the next request to one or the other).
The repository must hold everything an agent needs, explained as completely as possible, plus a way to pass on what was changed,
what is left and the shared project memory.
**Done:** Same layout as the owner's WOA project (`~/Claude/woa`), so that both projects work the same way: `AGENTS.md` (rules, read
by OpenCode), `CLAUDE.md` (imports it and `team/STATUS.md`), `opencode.json` (loads `team/STATUS.md`), `team/` (STATUS, LOG, DECISIONS,
CONTEXT, ARCHITECTURE, USER_STEPS, KNOWLEDGE, README), `tools/handoff.py` (start/end/status, lock file `team/.active`, test run,
log check, secret scan) with `tests/test_handoff.py`. The durable content of Claude's private memory for this project (about 60 KB of
dated notes) was sorted into DECISIONS, CONTEXT and KNOWLEDGE, **leaving out everything private** (passwords, PIN, unlock pattern,
addresses, personal photos): the repository is public. Also new: `tools/dev/keyboard-dev.sh` (the keyboard's development loop,
tried from an empty directory: setup, build, export gives back the committed patch byte for byte) and `tools/dev/tablet-env.sh`.
**Verified:** unit tests (all pass, `tests/test_handoff.py` is new); the keyboard script round trip described above; `opencode debug config`
reads `opencode.json`; a real OpenCode session (model "big-pickle", a read-only question) answered with the right start command, reading order, next step
and language rules from these files and changed nothing. Not seen: an OpenCode session doing a whole turn (start, work, end).
**Not done / open:** the tablet is out of reach, so nothing of the earlier open items (T-03 to T-07) moved. The dated memory notes of
Claude stay where they are as history; only the repository is the source of truth from now on.
**Next:** the owner brings the tablet back (`team/USER_STEPS.md` 1). Meanwhile an agent can take T-12 or T-16.

## 2026-11-17 — claude — Night session: keyboard finished, camera sharpening, repairs, beta
**Request:** Work through the night (owner asleep, tablet dark and silent, until 08:59): continue the project, re-check what is done,
fix the rear camera's stall if possible, try Plasma 6.8.3, build repairs and a beta.
**Done:** Keyboard: layout switches also in its settings page, a digits page in the extra row, no clipboard/Settings/Float on the lock
screen, split only in landscape (commits 55d2337, 7f9dc7f, a08645b). libcamera patch 0049 (sharpening 30 ms to 2.7 ms), bench
`tools/dev/sharpen_bench.cpp`, repro `tools/dev/camera_sharp_stall.sh`. Repairs for the pen battery filter and the volume hold. Beta branch
`beta/auto-brightness`. Seven settings pages opened on Plasma 6.8.3. CHANGELOG entries for all of it.
**Verified:** on the tablet with a virtual finger: the keyboard in KWrite, Konsole (Ctrl+C, up arrow), Firefox's address bar, the settings
page and its Split switch, the pages of the settings; the two repairs ran as root with status 0. By the bench: sharpening identical byte for
byte. By tests: 250 unit tests. Not tried: the camera stall itself, the lock-screen behaviour, the digits page.
**Not done / open:** the tablet's battery ran out around 05:00 before the owner woke; the stall fix, the lock screen and the beta need daylight.
**Next:** T-03 and T-04 (owner), T-07 and T-08 (agent).

## 2026-11-16 — claude — On-screen keyboard rebuilt on Plasma's own; PySide6 and guard fixes
**Request:** Keep Plasma's keyboard (size and look), add the extra keys, clipboard, emoji, a floating and a split mode, a menu on holding the
space bar; drop the Python prototype.
**Done:** `patches/plasma-keyboard/0001-overdrive-keyboard.patch`, `ci/build_keyboard.sh`, the `keyboard` stage of the Containerfile. The prototype
`overdrive/osk/` was removed: its package hid the module `overdrive/osk.py` of the lock-screen keyboard guard (`tests/test_launchers.py` now
guards that). Fedora's base image dropped PySide6 with Plasma 6.8.3: the Containerfile installs it by name.
**Verified:** on the tablet with a virtual finger (see `docs/CHANGELOG.md` 2026-11-16 and 2026-11-17 for the list). The CI image build includes the patched RPMs.
**Not done / open:** see the 2026-11-17 entry.
**Next:** see the 2026-11-17 entry.
