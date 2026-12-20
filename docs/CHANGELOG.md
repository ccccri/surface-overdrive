# Changelog

What was added, what broke, and what fixed it. Newest first. "Verified" means tried on the Surface Go itself.

## 2026-12-20

- **A PIN typed at the login screen no longer waits for the face** (beta/face-unlock): a look that was going on had to end first, up to 11 s with the camera covered (8 s of look, then PAM's
  delay). The PIN now ends the look and is checked at once. To be tried.
- **The login screen's PAM stack follows the image** (beta/face-unlock): Gaze's copy of it in /etc stayed the old one after an update, so a look that found nobody still counted as a wrong
  password and cost 2-3 s before the next one. The copy is made anew at each start. To be tried.

## 2026-12-19

- **Face unlock on the login screen too** (beta/face-unlock), after a restart, a log out or Switch User: touch the screen and look at it, no tap on Log In. With only the clock it does not look, so
  logging out while looking at the tablet does not log in again. A PIN typed during a look waits for its end; a look that finds nobody is not a failed login and does not count towards the lock
  of the account. sudo and the administrator prompts had the face already. To be tried.
- **Face unlock recognizes the face again at the moment it opens** (beta/face-unlock): to be fast it recognized a face once and then followed it, so a photo of the user taken away in front of
  another live face could have opened the tablet. Found by reading the code after the owner's photo test.
- **Face unlock refuses open eyes less often and looks without pauses** (beta/face-unlock): with the PIN pad up the infrared camera stays on up to 15 s at a time instead of 2.5 s on and
  2.5 s off; with only the clock it looks 2.5 s every 6 s, for a minute. The eye check is set on the owner's numbers and holding still no longer counts as "not live". To be tried.
- **Enrolling a face:** stronger blur while capturing, and a closing screen ("Your face is saved") instead of the last picture standing still.
- **Closed eyes and face unlock** (beta/face-unlock): the owner's closed eyes unlocked. The infrared pictures are so dark that the eye model called gently closed eyes open:
  each eye is now brightened first, read three times per frame, and five good frames in a row are needed (twelve once the eyes looked closed). Not yet proven on the owner's eyes.
- **Enrolling a face:** while the infrared camera takes its turn the ring stays, over "Capturing your face…" and then a tick and "Captured".
- **"Tap Again" on the lock screen's Restart, Shut Down and Log Out:** "Tap Again to Restart" took two lines, covered "Use Password" and shrank the PIN pad. Seen in a
  hidden copy of the lock screen drawn on the tablet, before and after; not yet on the real one.
- **The on-screen keyboard stays away from the administrator prompt when it is switched off** in the panel. Verified on the tablet, before and after.
- **Enrolling a face** (beta/face-unlock): a ring of fine marks that fills up replaces the oval and the dots, and the picture blurs under a running light while the infrared
  camera takes its turn (about a second per pose) instead of just freezing. Drawn in a mock-up; not yet judged on the tablet.
- **The screen turns sooner:** Fedora's iio-sensor-proxy looked at the accelerometer every 700 ms; rebuilt to look every 150 ms. Verified on
  the tablet by the owner (test copy); the sensor log shows events 0.15 s apart in steps instead of 0.70 s.

## 2026-12-18

- **The lock screen turns back to landscape at once** (it stayed frozen at the portrait size for about 5 s): after the turn it
  loaded Fedora's 4096x4096 JPEG XL wallpaper and decoded it for 5.3 s. Every size of the default wallpaper now leads to the
  screen-sized JPEG of its orientation: 0.1 s. Verified on the tablet (lock screen, turns by command, measured in its log).
- **The PIN keypad and the pattern dots keep their size:** the hidden media controls under the pad no longer take its room (it
  shrank whenever no player was active), the size is not worked out while the lock screen is still hidden (it came up giant
  after a relock) and it follows a turn at once instead of after 100 ms. Verified on the tablet in landscape and portrait by the
  owner (test copy, gone at restart).
- **Face unlock (Gaze) removed from the image, everywhere**, to start again from scratch (owner): no Gaze packages, daemon,
  System Settings page or ONNX Runtime; no infrared bridge, virtual camera module or infrared camera in the camera app; the lock
  screen no longer looks for a face before the swipe; `overdrivectl face` is gone. The lock and login screens take the password,
  the PIN or the pattern. Everything that was there is the git tag `gaze-v1-archive`. On the tablet, Gaze was turned off by hand
  first and its settings and face data were moved aside (/etc/gaze.off-20261218, /var/lib/gaze.off-20261218).

## 2026-12-12

- **Edit mode after a 4 s hold** on the desktop and on the panel (was 2 s; the owner's choice). Installed on the tablet; not yet tried.
- **Taps no longer lost to a moving finger:** a press now has to move 20 logical pixels (about 3.4 mm) before it counts as a drag or
  a scroll, instead of 10. Installed on the tablet; not yet judged by the owner.
- **Face model bench sandbox** (tools/dev/bench): ONNX Runtime and OpenVINO side by side on the tablet in a container. OpenVINO
  runs the large recognizer quantized to 8 bit in 216 ms instead of 634 ms, but its accuracy is not checked and Gaze cannot load
  Fedora's OpenVINO build yet. Measured on the tablet.

## 2026-12-10

- **Panel edit mode after a 2 s hold** like the desktop (a slow tap on a panel icon opened it). Installed on the tablet; the hold not tried.
- **PIN keys** look like a phone's: soft disc, thin rim, letters under the digits. **Pattern:** a stronger ring, smaller joined dots. Not seen.
- **"Gaze Settings" opens full screen**, so the face enrollment picture is as large as in System Settings. Verified on the tablet (window size).
- **On-screen keyboard switch in the system tray:** tap to choose whether the keyboard opens by itself when a text field is
  tapped; hold for the other choices and "Show the keyboard now". Plasma 6.8's own item hid in the tray's overflow. Loaded on the tablet, not yet seen.
- **Administrator prompt:** opens at 640 x 320 so Gaze's message no longer pushes Details, OK and Cancel out. Verified on the tablet (screenshot).
- **Screen recordings in MP4** (Spectacle): the graphics chip encodes H.264 at 4.5x real time on the tablet; the old default,
  WebM, was encoded by the processor, fell behind after about 20 s and then recorded nothing but kept the file growing.
  Measured on the tablet (encoders); a whole recording not yet made.
- **The white camera light with infrared is still off:** the kernel refuses the switch ("Device or resource busy", seen on the
  tablet). The bridge now keeps it on 2.5 s between two poses for the day it can switch it; a kernel change is needed first.
- **sudo over ssh skips face unlock** instead of printing "Please look at the camera" and then refusing (Gaze never accepts a face
  over ssh). Tried on the tablet: the check tells an ssh session from a local one; sudo itself over ssh not yet.
- **The floating on-screen keyboard stays bright** behind a password dialog, as the docked one does. Not yet verified.
- **Face unlock for sudo and the administrator prompts** too, when it is on: the face first, the password after it (D-034). Not yet verified.
- **Welcome Center opens maximized**: at its own size our pages did not fit the Surface's screen and showed a scroll bar. Verified (by the owner).
- **PIN and pattern pad**: bigger and always the same size (messages take one fixed line, the user name and the fingerprint hint are gone),
  keys that light up and spring back under the finger, pattern dots that pop with a small ring, a nine-dot icon on "Use Pattern", and no
  two-second wait after a wrong PIN or pattern (it is no longer tried as a password). Verified on the lock screen (the springier keys, the
  softer ring and the tighter rows when held sideways not yet).
- **Choosing a PIN in Screen Locking**: a "Next" button next to Cancel instead of the arrow by the 0. Not yet verified.
- **Administrator prompt** at least 640 x 300, so face unlock's message no longer pushes its buttons out. Not yet verified.
- **The launcher is a little taller** (528 instead of 509), so its list of categories no longer scrolls for a few pixels. Not yet verified.

## 2026-12-08

- **Face unlock with the infrared camera alone**, as Windows Hello does, with Gaze's large recognizer (the "maximum" one) and threshold 0.6, the infrared
  liveness check and eyes on the tablet. The front camera is no longer used: on this Surface the two cameras cannot run at the same time, so every check
  switched between them and took seconds. Faces must be enrolled again.
- Enrollment follows the face at the camera's pace: the large model runs only on the frame whose pose is right (it took 0.65 s on every frame).
- Gaze's enrollment window: large, the whole picture in its own shape (no black bars), no longer dragged around or bounced by a finger.
  Tried on the Surface from a test install: the window could no longer be dragged; the rest **not yet tried**.
- Enrollment shows a drawn face that turns the way you should turn (with an arrow), instead of the infrared picture; the switch "Show the camera" brings
  the picture back. The window is as wide as the screen allows with the picture area filling it. The capture no longer freezes enrollment: the large model
  works on another thread while the camera keeps going. Built and unit-tested, **not yet tried** on the Surface (test install /var/tmp/so-deploy5).
  Tried on the Surface: the dialog still scrolled and the drawn face looked poor (owner).
- Enrollment guide, second version: a plain 3D head (a mannequin's) turns the way you should turn, inside a ring of ticks that fills as the poses are
  captured; it turns green on each capture. The dialog fits the tablet's screen (picture area 0.44 of the window high). The infrared LED is brighter
  (292 mA instead of 195), and the white light by the front camera now also shows when the infrared camera works. **Not yet tried** on the Surface
  (test install /var/tmp/so-deploy6); the head was checked on renders made on the PC.
- The head built from spheres was rejected by the owner (not installed). Now the guide shows a real mannequin bust (a free CC0 model, smoothed) inside a
  disc, like a profile picture, turning the way you should turn. Checked on renders on the PC, **not yet tried** on the Surface (/var/tmp/so-deploy7).

## 2026-12-07

- **Face unlock, second round** (after the owner's first try on the Surface: enrolling worked with the infrared camera alone, the LED did not visibly light).
  - A switch at the top of Gaze's own page in System Settings (Gaze) turns it on and off; the command stays.
  - Both cameras together: Gaze now checks the front camera and the infrared one, with the strictest checks (larger models, threshold 0.6, liveness
    checks including the infrared one, eyes open on the tablet, faces sealed with the TPM); in light both must recognize you, in the dark the infrared camera
    alone decides, so the face still unlocks in a dark room. Faces enrolled before must be enrolled again.
  - The infrared bridge measures, every time it starts, the picture without and with the LED and writes the result to the journal and Gaze's
    page: the next try says whether the LED lights.
  - **The infrared camera for every app**: a second camera, "Surface IR Camera", in the camera app (Front, Rear, Infrared), in browsers and in any app that uses
    PipeWire cameras. Its LED flashes while it runs. Face unlock keeps a camera of its own that apps cannot write to.
  - The Surface Overdrive Tour has face unlock in its list and a shortcut to set it up.
  - `gaze doctor` no longer says the processor cannot run Gaze.
  Tested by unit tests and by building; **not yet tried on the Surface**.
- **Face unlock with the infrared camera, off until you turn it on** (`overdrivectl face on`). [Gaze](https://github.com/GunduLabs/gaze) is in the image for
  the lock and login screens, fed by our bridge from the infrared sensor, which also drives the square infrared LED. Password, PIN and pattern keep working;
  `sudo` is not touched. The image follows Gaze's newest version and the build stops if our patch no longer fits.
  On the login screen the face is checked when you submit the form, not on its own.
  Verified: the infrared sensor streams and the LED lights (with test scripts), and the rebuilt Gaze daemon starts on the Surface's processor (in a test
  container). **Not yet tried**: the bridge, Gaze with it, enrolling and unlocking.

## 2026-12-03

- **Camera boost no longer flips the power profile on every camera restart.** Each profile change on this system runs rpm-ostree and bootc and remounts
  the disk (TuneD 2.28); fifty quick camera restarts in a test made the tablet unresponsive. The performance profile now stays 20 s after the camera stops.
  Tested by unit tests; not yet tried on the Surface.
- **Faster `overdrivectl`.** Commands load only what they use and the health checks run side by side. Measured on the Surface from a test copy: the NFC and
  pen pages' refresh 0.22 s -> 0.10 s, `overdrivectl status` 0.63 s -> 0.37 s with the same output.
- CI uses `actions/checkout@v5` (GitHub deprecated the Node 20 actions).

## 2026-11-17

- On-screen keyboard, last additions of the night (in the patch, tried on the tablet only as far as noted): the three
  layout switches (extra keys, split, floating) are also in the keyboard's own settings page (System Settings, On-Screen
  Keyboard; seen open, and Split toggled there reached the settings file); Fn in the extra row now goes round three
  pages (keys, digits and `- / : @`, function keys); in a terminal Ctrl+C, the up arrow, a command and Enter worked;
  in Firefox's address bar typing, Ctrl+A and the space bar's cursor worked. The digits page was written last and not
  seen.
- On-screen keyboard, found reading it again: the clipboard list could be opened on the lock screen, where whoever
  holds the tablet has the keyboard (what was copied in the session, passwords included, in the hands of a stranger).
  While the screen is locked the keyboard now has no clipboard (the menu entry is greyed, the key of the extra row is
  gone, an open list closes when the screen locks), no Settings and no Float; unknown counts as locked, as it does at
  the login screen. Checked unlocked on the tablet (the list still opens); the locked side is by the code and the
  test of the patch, not seen.
- Camera sharpening made cheap (libcamera patch 0049). The unsharp mask behind "sharpness" in the Cameras page went
  over the picture one pixel after the other on the thread that also hands the buffers on: 30 ms for a 2560x1920 frame
  on the tablet's processor, a whole frame's time at 30 fps (measured with the same loop outside libcamera,
  `tools/dev/sharpen_bench.cpp`). It is now split over the processors and done sixteen pixels at a time: 2.7 ms, the
  same picture byte for byte (the bench compares the two on noise, flat and extreme pictures, odd sizes, every
  strength, and fails on one differing byte). This is the suspected trigger of the camera that stops after a change
  of the profile with sharpness above zero at 2560x1920 (open since 2026-11-11). **Not tried on a camera**: written at
  night with the tablet in a dark bedroom and the cameras left off. The reproduction of that night is now
  `tools/dev/camera_sharp_stall.sh`; whether the stall is gone has to be seen with it. Why one late frame can stop the
  camera for good, rather than cost a frame, is still not explained.
- Plasma 6.8.3 (the image of 2026-11-16): seven of the eight settings pages opened on the tablet (About, NFC, Power,
  Screen Locking, Sound, Drawing Tablet, Software Update): all drawn, no error of ours in their logs. The Cameras page
  was left out (it turns a camera on). Still to look at by eye on 6.8.3: the patched parts of Plasma itself (lock
  screen, desktop hold, task manager's Force Quit, the Brightness popup, Discover).
- The two new repairs were run on the tablet as the administrator (`udevadm trigger --action=add
  --subsystem-match=hid --settle`, `modprobe intel_hid`): both end with status 0 in a fraction of a second, the
  touchscreen stays, no fake battery appears, the volume hold stays on.

## 2026-11-16

- **On-screen keyboard: Plasma's own, with additions** (`patches/plasma-keyboard/0001-overdrive-keyboard.patch`,
  `ci/build_keyboard.sh`; Fedora's `plasma-keyboard` rebuilt with a `.overdrive1` release, Fedora's kept when the
  patch does not apply). What the owner asked for after trying the prototype: the keyboard he already has, same size
  and look, with more on it.
  - *Hold the space bar*: a strip opens over it (Float/Dock, Split, Extra keys, Clipboard, Emoji, Settings); an entry
    is chosen by sliding onto it and lifting the finger, or by a tap. *Slide on the space bar*: the text cursor moves.
  - *Extra keys*: a row above the letters with Esc, Tab, Ctrl, Alt, Meta, the arrows, Home, End, PgUp, PgDn, Del, and
    F1 to F12, Ins and PrtSc behind Fn. Ctrl, Alt and Meta are armed by a tap and hold for the next key, also a letter
    of the keyboard (Ctrl then A). They are typed on a keyboard device of the program (/dev/uinput): KWin drops the
    modifiers of the key symbols an input method may send.
  - *Clipboard*: the last eight texts of Plasma's clipboard, a tap types one. *Emoji*: a grid of the common ones.
    Both open over the upper key rows, so the window being typed into is not pushed around.
  - *Floating*: the keyboard leaves the bottom edge, is moved by the bar at its top and sized by the corner beside it
    (width and height apart; never taller than the docked keyboard, never under 18% of the screen height or 34% of
    its width); place and size are remembered. KWin puts an input panel at the bottom centre whatever its window
    says, and keeps the focused window clear of it, so the floating keyboard is a layer-shell window of its own; the
    input panel stays behind as one point at the bottom edge, which says when the compositor wants a keyboard. While
    the screen is locked the keyboard is always the docked one (the other window is not shown there).
  - *Split*: the docked keyboard in two halves with a gap of a third of the screen, for the thumbs (letters only; the
    symbol pages stay whole). English and Italian layouts. Only on a screen that lies on its long side: upright, the
    halves would be a third of the short side each, so the keyboard stays whole there and the menu entry is greyed.
  - *More on a long press*: every letter now has the digit or sign printed in its corner (1 to 0 on the top row,
    `@ # $ % & - + ( )` on the middle one, `* " ' : ; ! ?` on the bottom one) and more accented forms; the full stop
    gives `! ? … : ;`.
  - Verified on the Surface with a virtual finger: typing, the space bar's tap, slide and hold, each menu entry,
    Ctrl+A, the clipboard list, an emoji, floating (moved, made larger and smaller, place kept over a restart of the
    keyboard), split (both halves, both space bars). In the night, with the packages of the image installed
    (`plasma-keyboard-6.8.3-1.fc45.overdrive1`): the long-press popup (E: `ê 3 ë è é ē ę ė €`, the digit chosen when
    the finger just lifts), the Italian layout split (O: `ò ó 9 ô ö º`, the accented letter first), a text field
    focused with a mouse while the keyboard floats (it stays away, as the docked one does), the upright screen (whole
    keyboard, the extra keys as a strip to flick). Not tried: the lock screen (it needs the owner's pattern to come
    back from), applications under XWayland.
- Health monitor: two more *Repair* buttons in Software Update (`maintenance.REPAIRS`). "Pen battery filter" plays the
  appearing of the touchscreen again, which attaches the filter (`udevadm trigger --action=add --subsystem-match=hid`);
  "Volume buttons hold to repeat" loads `intel_hid`. Both ask for the administrator. Not provoked on the Surface: the
  two checks are fine there. The other checks (modules, kernel, libcamera, tuning, signing key) keep their
  explanation only: what mends them is another image or a restart, which the update guard already offers.
- To check after the next start: the settings pages and the patched parts of Plasma on 6.8.3 (the image of today has
  it; they were verified on 6.8.2).
- The floating keyboard prototype is removed (`src/overdrive/osk/`, `overdrive-osk`, its menu entry). Two reasons. The
  owner tried it and wants Plasma's own keyboard with the additions instead (being made: see the next entries). And
  its package `overdrive/osk/` hid the module `overdrive/osk.py` of the lock-screen keyboard guard: in the images of
  a7f07c8, b748cba and 69e75cc `overdrive-osk-guard` dies at its start ("cannot import name 'main'"), so the keyboard
  switched off in the panel does not come back on the lock screen and the PIN pad is not reset at an unlock. Found by
  reading, before any of those images was started on the Surface. `tests/test_launchers.py` now imports what every
  launcher of the image names and refuses a package beside a module of the same name.
- The image 45.20261116.0 had no PySide6: Fedora's base image dropped `python3-pyside6` with Plasma 6.8.3, and the
  camera app and the floating keyboard did not start ("No module named 'PySide6'"; seen on the Surface after its
  restart). The Containerfile now installs it by name, with `python3-gobject` and `gstreamer1-plugins-good-qt6`, and the
  build fails when an import of the apps or `qml6glsink` is missing. The installer's own password windows are shown
  only where the system to be replaced has PySide6; elsewhere pkexec and kdialog ask, as before.
- Floating keyboard seen on the Surface for the first time (started by hand, PySide6 put back in the test overlay): it
  comes up over the desktop at the expected size. Typing on the tablet is still to be tried by the owner.
- Floating on-screen keyboard, a prototype (`overdrive-osk`, "Floating Keyboard" in the menu; `src/overdrive/osk`). What
  the owner asked for: a keyboard that leaves the bottom edge and goes anywhere, with the clipboard history on it. It
  is one transparent window over the screen (layer shell, overlay layer, never takes the keyboard focus) of which only
  the keyboard's rectangle takes touches; keys go out through a virtual keyboard device (/dev/uinput, which Fedora KDE
  already opens to the user at the screen), so every application gets them. On it: floating or docked, moved by its
  grip, three sizes steps and three opacities, a number row, accents on a long press (slide to choose), the cursor
  moved by sliding on the space bar, backspace that repeats, shift and caps lock, a row of Esc/Tab/Ctrl/Alt/arrows/
  Home/End/Del and Undo/Cut/Copy/Paste/All, a symbols page, an emoji page, word suggestions (the user's own words
  first, learnt as they are typed; two spaces make a full stop; a capital after one), the clipboard history of Klipper
  as chips that paste. Characters the keyboard layout cannot type (accents, emoji) go through the clipboard, marked
  sensitive so that the history skips them, and the clipboard gets its contents back.
  Limits, by design of a prototype: it is not an input method, so it does not come up by itself when a text field is
  touched (its tab at the screen's edge, or the menu entry, shows it) and Plasma's own keyboard still does; the key
  table is for the "us" layout; pasting uses Ctrl+V, which a terminal does not take.
  Added after the first trial: Plasma's own keyboard came up on a touch in a text field and covered ours, so while ours
  is shown Plasma's is switched off (KWin's VirtualKeyboard mode 0, its mode given back when ours is hidden or ends) and
  never on the lock screen, where Plasma's must stay; pastes use Ctrl+Shift+V when the focused window is a terminal (a
  small KWin script tells the keyboard the class of the active window); word learning is off unless turned on (the
  keyboard cannot tell a password field, so a password of letters would be kept and offered); a warning when the
  desktop's layout is not "us"; PgUp, PgDn, Ins, Super and F1-F12 in the extras row; docked, the keys share the width.
  Drafts, not proven: "auto" (ours comes up in place of Plasma's on a text field; off by default). On the PC, mode 0
  kept Plasma's keyboard away in a clean run, but in one run it still came up over ours (it was already up when ours
  started): to be looked at on the tablet. The terminal paste and the lock-screen rule are covered by unit tests only.
  Tried on the PC (the same Plasma 6.8.2 and layout; the tablet's screen was locked) with a virtual finger into KWrite:
  typing, a suggestion, "è" by long press, "ô" by long press and slide, the cursor by the space bar, Ctrl then "a"
  then backspace, a capital, two emoji.
- Camera app: the camera is let go while nobody can see the picture. The preview stops when the screen is locked or the
  window has been out of sight for three seconds (minimized, another desktop, the screen off) and starts again when it
  is back; never while a video is recorded. An app left open kept the sensor, the image processor and the
  "performance" power profile running. Tried on the tablet: minimized, the camera node goes to "suspended" within
  seconds; restored, it runs again with a live preview; visible, it stays on. Not tried: the lock screen.
- NFC tag contents and logs that leave the tablet (the owner's decision): the system journal keeps them, readable by
  administrators only; the report for a bug report, the only log of ours meant to leave the tablet, leaves them out
  (done on 2026-11-15, see below).

## 2026-11-15

- Installer, first enrolment of the module key on real firmware (after `mokutil --reset`): the key was queued, then the
  install stopped with "the certificate could not be registered". `mokutil --test-key` ends with status 1 for a key that
  is enrolled or queued, and with pipefail the "mokutil | grep" checks failed. root-step.sh now reads mokutil's text,
  never its status; the tests' pretend mokutil ends the same way as the real one.
- Installer's password windows (the owner's remarks from that install). The administrator password was asked by
  pkexec's window, which can only say "Authentication is needed to run /tmp/.../install-surface-overdrive as the super
  user": a window of our own now says "Enter your password to install Surface Overdrive" (`installer/ask.py`, PySide6
  from stock Kinoite; the password goes to `sudo -k -S`, checked first and asked again when wrong). polkit's window stays
  for a user outside the wheel group, kdialog when PySide6 is missing. The one-time password of the key is one window
  with two fields (it was two kdialog windows), each with one large "show" button and no "clear" button next to it.
- Installer: the screen went off during the install (stock Fedora dims and locks after a few minutes). The installer
  now keeps the screen on and the machine awake while it runs (`kde-inhibit --power --screenSaver` around a `tail
  --pid` of the installer: released when it ends, however it ends). Checked on Plasma: inhibition listed while the
  process lives, gone after, no process left.
- "About this System" scrolled in two halves on a fresh install. At the 145% scale Plasma picks there the window is 1242
  points wide; our sensors took 26 grid units and left Plasma's form too narrow for labels next to values (Kirigami 6.31
  collapses it under about 32 grid units), so every label went above its value and the page was twice as long. The
  sensors take 19 grid units now: the whole page shows at once and nothing drags. The firmware line is a form entry
  again at the end of the hardware list (Plasma 6.8 no longer uses a FormLayout, so it had fallen back to the sensors'
  box). The serial number has its dots with the show and copy buttons again (Plasma 6.8 nests its "Show" button deeper
  than the search went). What is left of the height is shared above and below, so the list and the sensors sit in the
  middle of the page, and the sensors have roomier rows and a larger light value. The sensors panel no longer drags up
  and down when it shows whole (it bounced under the finger). Seen on the tablet.
- Sensor readers piled up (found while looking at that page): the page started `overdrivectl sensors` every 0.4 s
  without waiting for the answer, each asks the sensor hub seven values one after the other, and on a slow moment they
  queued behind the hub: 627 processes, load 570, the memory full, an empty panel. The page now keeps ONE reader for
  its whole life, `overdrivectl sensors follow`, which reads again and again and answers a line each time (motion every
  round, light every fifth; paused while the page is hidden; ends with the page). It cannot queue behind itself, and
  without a Python start-up per reading the bars get about 8 values a second on the tablet instead of 2. The rear
  camera's focus poll of the Cameras page (every 0.3 s) waits for its answer before the next.
- Wallpaper page (System Settings, and the desktop's settings): the page around the grid of pictures is a scrolling
  area with nothing to scroll, but a finger dragged it up and down and such a drag did not move the pictures. Every
  scrolling area around the grid now stops at its ends and takes drags only when it has something to scroll
  (`ci/patch_plasma_defaults.py wallpaper`, on the image wallpaper's ThumbnailsComponent.qml). Checked on the tablet by
  the areas' state (outer: not interactive, grid: interactive), not yet with a finger.
- Review of the whole project while the image built (static checks: pyflakes on all Python, ShellCheck on all scripts,
  both clean but for unused names; then the always-running services and the pages read for the faults found today):
  - Camera boost (the "performance" profile while a camera streams) read one line of `pw-dump --monitor` per wake-up
    through Python's buffered file: the rest of a chunk stayed in that buffer until PipeWire said something else, so
    the profile could be held or released one event late. It now takes everything the pipe has at each wake-up, and the
    watcher accepts output cut anywhere (tested at every cut).
  - Every scrolling area of our pages, and of the Plasma pages inside them, stays still when it has nothing to scroll
    (`Bars.qml`, which already walks each page): the fault of "About this System" and of the Wallpaper page was the
    same everywhere a page fits. The tour's "Make it yours" page too.
  - Wallpaper fitting service: asleep in the kernel until a wallpaper settings file is saved (inotify on the
    configuration folder) instead of looking at the files' dates every 4 s for the whole session.
  - NFC daemon: with no tag it sleeps until the next re-arm of the reader (10 s) instead of waking every 2 s.
  - Sound page: "Settings for" did not follow the output being edited. Its binding named the box's own list
    (`outputs`) from inside a Binding, where that is not in scope: "ReferenceError: outputs is not defined" at every
    open of the page (found by opening every page and reading what they logged).
  - Settings pages' backend: at most 12 `overdrivectl` calls running at once; past that a call is refused and answered
    as failed. The pages wait for their answers now, and this makes a pile of readers impossible whatever a page does
    (compiled; not yet run on the tablet).
  - Read in full and found sound: the privileged helper (two fixed actions, fixed arguments), the PIN and pattern
    unlock (hash, tries, block, PAM entry point), the on-screen keyboard guard, the sound routing service, the NFC
    daemon and notifier, the health watcher.
  - The report for a bug report held what NFC tags had said: both NFC services log every tag with its number and its
    contents (a web address, a contact, the password of a Wi-Fi network), their log is part of the report, and the
    report is attached to a public issue. Those lines keep the time, the kind of tag and the duration; the number and
    the contents are left out (found reading `maintenance.py`; tested with a Wi-Fi tag's lines).
  - Camera preview of the settings page: of several frames arriving together only the newest is copied, and the page
    is told "there is a picture" once, not at each of the 30 frames a second (compiled; not yet run on the tablet).
  - Cameras page, focus meter of the rear camera: one reader for the life of the page (`overdrivectl camera rear
    follow-focus`, five readings a second, paused without a preview) instead of a new overdrivectl every 0.3 s that
    described the whole camera (controls, every preset read twice) to give one number (found reading `camera.py`;
    compiled and tested off the tablet, not yet run on it).
  - Camera app, read in full: a photo asked for just as the preview stopped (a camera switch, a stall) left its empty
    file in the gallery, and the first frame of the next preview was saved into it; the empty file is now removed and
    the request dropped. Applying a preset deleted meanwhile in Settings raised an error instead of doing nothing.
  - Read in full and found sound: the equalizer and the camera settings module.
  - QML linted (qmllint of Qt 6.11 over the pages, the camera app and the tour): the pen test's own `state` property
    shadowed the `state` every Item has; renamed `penState`. The rest of what it reports is names reached through
    the page's context, which the pages' logs on the tablet show working.
  On the tablet, measured after 4 h 52 min: our services together used 14 s of processor (NFC daemon 6.8 s, camera
  boost 4.2 s, wallpaper 1.6 s, the others under 1 s each), no failed unit of ours, health check all ok. Tried there:
  the wallpaper service uses 0 ms while idle and wakes on a save; the camera boost holds "performance" when the camera
  app opens and releases it when it closes; all eight pages open without an error of ours in the log. Not seen: the
  pages' pictures (the screen was locked and off), so the stillness of the scrolling areas is checked only on "About".
  Not ours, left alone: three kioworker (thumbnail) crashes at exit when System Settings was killed by these tests,
  two "binding loop" warnings of Plasma's own sound page, drkonqi's pickup service timing out.
  On the tablet on 2026-11-16, with the night's pages and services put on it: the eight pages opened one by one, each
  pictured and its log read (no error of ours; two binding-loop warnings of Plasma's own sound page). Rear camera page:
  one `follow-focus` reader while the preview runs, none after the page closes; the "performance" profile held within
  the page's start and released when it closes. "About this System": one `sensors follow` reader, none after closing.
  With a virtual finger held at the end of a drag: the sensors panel and Plasma's list of "About this System" do not
  move (only the live values change), the form of the Wallpaper page does not move, its grid of pictures scrolls, and
  the sidebar of System Settings scrolls (the control that the finger arrives). Not run: the limit of 12 calls (nothing
  reaches it any more).
- A default Konsole window on the tablet is 110x28 characters: the show fits (88x26 at least) without resizing it.

## 2026-11-14

- Installer, from a full run on the tablet (the real rpm-ostree, driven in a terminal): run again on a system that is
  already on the image it failed ("Old and new refs are equal"); it now brings the system up to date instead. Clouds no
  longer draw over the frame (the scene is clipped to it; checked on every frame at three sizes).
- Seen on the tablet's screen, one by one (screenshots; touch through a virtual finger): the eight settings pages inside
  System Settings, the camera app, the three introduction pages, Firefox's toolbar, the installer in Konsole, the
  launcher on a swipe up from the bottom edge, no edit mode after a 1.2 s hold and edit mode after 2.6 s, Force Quit in
  a task's menu (it ended KWrite), the lock screen and its pattern pad (unlocked with the owner's pattern).
- Introduction: the Embedded Cameras page is "Embedded Cameras tuning" with an icon of its own (a lens beside three
  sliders, overdrive-camera-tuning): "Cameras" and "Camera app" read as the same thing, with two camera icons.
- Drawing Tablet: the Pen tab comes first and is the one in front when the page opens (Plasma's order is Display, Pen);
  "display" as the page's argument opens it on Display.
- The big clock of the lock, login and shutdown screens shows 24-hour time ("14:07", it was "2:07 PM" with English as
  the language); the date under it is unchanged (ci/patch_plasma_defaults.py clock). Seen on the tablet's lock screen.
- Embedded Cameras opens on the front camera (it opened on the rear one); the Camera app still opens it on the camera
  in use.
- Drawing Tablet, Pen tab: Plasma's settings next to our pen test fit the screen again, without scrolling. Plasma 6.8
  builds the tab from Kirigami.FormEntry items, which our tidying did not know (it looked for FormLayout labels, and not
  deep enough for the pressure curve): "Left-handed mode", greyed out, was back, the curve was full size and the pane
  scrolled. Unsupported entries are hidden again, the two-line explanations under Pen and Mouse are gone, the curve is
  7.5 grid units. Seen on the tablet: the whole pane, down to Calibrate, with no scroll bar.
- Introduction: its buttons open the pages inside System Settings (`systemsettings kcm_...`), not each page alone in a
  small window of its own (kcmshell6) from which the other settings could not be reached.
- The screen locks itself after 15 minutes, not 5 (/etc/xdg/kscreenlockerrc); on battery it dims after 5 and turns off
  after 10 minutes (4 and 8 before). A user's own choices still win.
- Installer: the picture fills a maximized Konsole (up to 156x44 characters; it stopped at 124x34 with empty margins).
- First login on the new image, with the panel put back to stock Kinoite's first (pager, Fedora's settings): panel
  there with the owner's settings and no pager, the introduction open once, no failed unit, health check ok, both
  cameras at 30 fps.

## 2026-11-13

- Installer: one administrator password, in a window (pkexec) instead of the terminal's sudo; the one-time password of
  the module key in a window too (kdialog), asked only when the key is not enrolled. The terminal shows the machine
  (neofetch style), then a scene following the progress (Tux sends an old window logo away and builds a house brick by
  brick while the image comes down, the roof while it is written, fireworks at the end) above the numbers: percentage,
  step, layer, amounts, speed, time left, rpm-ostree's last line (all of it in ~/surface-overdrive-install.log).
  `installer/install.py --demo` plays it without installing.
- Installer: on a machine whose key was already enrolled it still said to expect the blue MOK screen. The test ran as
  the user, who cannot read the firmware's key list (root only), so the key looked missing; mokutil then skipped the
  import silently. The test now runs as the administrator (installer/root-step.sh), and the import is checked.
- Fresh Fedora 45 installs mount /boot and the system read-only (ostree's read-only sysroot, composefs). Three units
  failed at every boot: overdrive-bootconfig (the GRUB countdown was never written: it now writes from a mount namespace
  of its own where /boot is remounted writable, then back; the system's /boot stays read-only), systemd-remount-fs
  (it tried to remount the composefs root by fstab's "ro"; skipped on ostree systems, where ostree-remount does that)
  and the user unit grub-boot-success (skipped while /boot is read-only). Verified on the reinstalled tablet.
- Panel: the owner's settings (dodge windows, translucent, floating, no pager) also on a panel that already exists. A
  fresh install makes its panel at the first login, on stock Kinoite before the switch to the image, so the image's panel
  template never applied to it. First done with a Plasma update script: removing the pager from it while plasmashell
  started left the first session on the image without its panel and with a desktop that ignored touches (reproduced:
  pager put back, script run again, no panel window). Now `paneldefaults` writes Plasma's files before plasmashell
  starts (ExecStartPre, once per user). Verified on the reinstalled tablet: panel there, pager gone, settings applied.
- Firefox: the voice search button sits right of the address bar again. On a new profile Firefox put it at the end of
  the toolbar, next to the extensions menu (its manifest can only ask for the toolbar). An autoconfig file
  (/usr/lib64/firefox/surface-overdrive.cfg) moves it once per profile, then leaves it where the user puts it. Firefox
  160 moved CustomizableUI to moz-src:///browser/components/customizableui/; the old path is tried too. Verified on the
  owner's profile and on a new one.
- Introduction to Surface Overdrive in Plasma's Welcome Center: three pages (what it is, with links to the project; the
  settings it adds, one button each: PIN or pattern, cameras, camera app, sound, pen, NFC; updates, health check and
  where to report a problem). They open once at the first login on the image (overdrive-welcome; a brand-new user gets
  them after Plasma's own pages instead), and "Surface Overdrive Tour" in the application menu opens them again.
- Installer: the administrator window names what it runs, "install-surface-overdrive" in a
  surface-overdrive-installer folder (it showed /bin/bash and a temporary file; a policy file with a message of our own
  cannot be installed before the switch). The picture fills the terminal between 88x26 and 124x34: Konsole opens
  maximized in tablet mode, and asked for a fixed size it shrank its text area into the top left corner; it is now asked
  to grow only when it is smaller than the minimum.
- Installer: rpm-ostree's real output ("[n/N] Fetching ... done" per layer, then nothing until it stages the
  deployment) read right: the layer count from its "[n/N]", and after the last layer the step says the image is being
  written and the percentage creeps on instead of standing at 86%.
- Streaming moved out of the image, to a project of its own: the PC side (`tools/pc-companion`), Moonlight's touch
  library and per-user settings, the KWin script giving Moonlight its own desktop, the landscape-only rotation while
  streaming, Moonlight itself (no longer preinstalled) and Tailscale. On an updated tablet Tailscale goes away; Moonlight
  and its user settings stay until removed by hand. The entries below about them are kept as history.
- Xournal++ is no longer preinstalled (owner's choice; an installed copy stays).
- Front camera: the auto exposure stops at 33 ms, a steady 30 fps (it lengthened frames up to 60 ms, 16 fps in an evening
  room, swinging up to 29 as the light changed). Same brightness (mean luma 100 against 99), more grain where things move.
- Desktop: the 2 s hold for edit mode also stops when the virtual desktop changes or another app's window becomes active
  (a three-finger swipe to another desktop took the finger with no release reaching the desktop, and edit mode came on
  2 s later behind it). The default panel has no virtual desktop pager.

## 2026-11-11

- PC side: opening Sunshine from the application menu started a second Sunshine next to the one the user service runs;
  the two clashed (restarts, a lost portal grant) and every start tests the encoders with about ten screen-sharing
  sessions, each a "Started Remote Desktop" notification. The menu entry now runs sunshine-open (starts the service only
  when it is not running, then opens Sunshine's page), and without an NVIDIA card Sunshine goes straight to VA-API (the
  NVENC and Vulkan tests failed anyway, two sessions fewer). The "Remote Control Started" popup is off (owner's choice;
  for every app). Verified: a Sunshine start with no notification, the grant kept.
- PC side: the tray's microphone and "Remote Control" icons are hidden during a session from the Surface (surface-screen-tray;
  Sunshine records the PC's sound for the whole session, which Plasma shows as the microphone in use). Sunshine's sound
  outputs are named "Stream to Moonlight" (2.0, 5.1, 7.1) instead of sink-sunshine-*: made before Sunshine starts
  (sunshine-sinks), and Sunshine takes them. The Surface's microphone on the PC is "Surface Microphone" again (the
  description lost its space: "SurfacesMicrophone"). install.sh no longer restarts Sunshine during a stream (its check saw
  only TCP and ended a session on 11-11).
- PC side: one sound output for streams, "Surface Stereo Out" (sunshine-sinks makes it before Sunshine starts and unloads
  Sunshine's 5.1 and 7.1 ones after); Bazzite's "Virtual Headphone Surround" turned off (ujust setup-virtual-surround
  disable) at the owner's request, the monitor's speakers made the default again.
- Sunshine unloads its sinks when a session ends and makes them again (with its own names, 5.1 and 7.1 too) when the next
  starts: sunshine-sinks also runs before every app (global prep, "session") and trims 5.1/7.1 10 s after. install.sh's
  check for a running session needed both session marks and restarted Sunshine during one again: fixed (either mark).
- While Moonlight streams, the Surface turns only between landscape and upside-down landscape (overdrive-stream-rotation):
  turned to portrait, KWin rotated the screen and Moonlight shrank the PC's landscape screen into it. KWin's automatic
  rotation is off for the stream (the setting is kept on disk until put back) and the service follows the accelerometer
  itself. Verified on the tablet with a simulated stream: policy off during it, inTabletMode back after.
- The desktop enters edit mode after a 2 s hold on an empty spot instead of Qt's 0.8 s press-and-hold, which touch
  gestures kept hitting (ci/patch_desktop_hold.py: the desktop's own trigger is Manual, its press handler starts a timer that
  moving, lifting or a gesture's cancel stops). Context menus by touch keep 0.8 s; edit mode is still in the right-click
  menu. Verified on the tablet with a virtual finger: 1.2 s nothing, 2.6 s edit mode, a finger moving for 2.8 s nothing.
- OPEN: changing the camera profile while a camera streams at full size with software sharpening on (the Sharpness slider
  of the Cameras page, front camera at 2560x1920) can stall the camera until its service restarts: libcamera stops
  completing a request, no thread is busy (a lost frame in the IPU3 pipeline's bookkeeping, our patches). Found with a
  script rewriting the profile; one change is sometimes enough. Meanwhile the Cameras page sends slider values at most every
  0.5 s and shows "Restart the cameras" when the preview gets no pictures (overdrivectl camera <cam> restart).
- PC side: the on-screen keyboard did not show during Extended Display: the monitor had been off a moment before the
  session and plasma-keyboard, left with no screen ("creating placeholder screen"), never showed again. surface-screen-start
  now starts it again in Extended Display too (it already did for Desktop). Fixed on the PC during the session.
- Cameras named "Surface Front Camera" and "Surface Rear Camera" in applications and browsers (wireplumber
  92-surface-overdrive-camera-names). Verified on the tablet.
- The Moonlight desktop goes as soon as Moonlight quits (it waited 3 s; it still waits for Moonlight's window after a
  stream's full-screen one closes) and is known by its id, so a desktop of the user's with the same name is never removed.
  On the tablet an old test copy of this script in ~/.local/share/kwin/scripts (11-07) had been running instead of the
  image's: moved to ~/.local/state/overdrive-old-kwin-scripts. Verified: the desktop gone 0.3 s after Moonlight quit.

## 2026-11-12

- "Force Quit" in the task manager's context menu (hold or right-click an open app's icon in the panel): ends a hung app at
  once, where Close waits for the app to agree. The systemd unit Plasma started the app in is killed whole, so a Flatpak's
  wrapper and sandbox go too (Xournal++ left its wrapper behind when only the app's process was killed); never anything
  but an app- unit or the app's own process. The applet's QML is compiled into it: ci/patch_taskmanager.py and
  ci/build_taskmanager.sh rebuild only org.kde.plasma.taskmanager.so from Fedora's plasma-desktop sources. Verified on the
  tablet: the applet loads, and the kill of kcalc's unit took its sandbox with it; the menu itself still to be tried by touch.

## 2026-11-07

**Streaming from the PC**
- Moonlight opens on a virtual desktop of its own, next to the current one (KWin script `overdrive_stream_desktop`): a
  three-finger swipe sideways on the touch screen goes back to the Surface's desktop while the stream keeps running.
  The desktop goes when Moonlight closes. Verified on the tablet: the desktop is made and Moonlight moved there.
- PC side (tools/pc-companion): touch, pen and absolute mouse stay mapped to the Surface's screen for the whole session;
  Moonlight's "Optimize mouse for remote desktop" makes the pen point where it touches.
- Two apps instead of the home/away guess: "Extended Display" (the old "Surface Screen", always a second screen below
  the monitor) and "Desktop" (from the Surface the only screen, in tablet mode; from a phone or another PC the monitor as
  it is). The scale set during a session is kept for the next one of the same kind. Before every app, Sunshine's global
  prep clears what a session of ours may have left (monitors off, the virtual screen), so phone and game streams start
  clean. Verified from the tablet: both apps, and everything back after quitting.
- Fixes after the first real use: Extended Display showed the PC's 16:9 monitor (Sunshine reads output_name when a
  stream starts, and keeps the display of a capture still running: now set once, by name); Desktop at 125% came out
  shrunk in a corner (the portal gives a scaled screen at its logical size: the screen is now always at 100%, and a scale
  set during a session becomes a smaller screen that the Surface enlarges, followed by Sunshine live); Extended Display
  away from home asks on the Surface (Desktop instead, anyway, cancel). "Connection terminated -1" on quitting was a
  second Moonlight opened from the menu while the first still streamed on its desktop: the KWin script keeps one
  Moonlight, closing the older one cleanly, and removes the Moonlight desktop 3 s after the last window (a quick remove
  and add had once taken the user's last desktop). Verified from the tablet: the away dialog, Desktop at 125% filling
  the screen, a live scale change, two Moonlights in a row with no error.
- Taps became drags on the PC after a three-finger swipe on the Surface: KWin cancels the touch points of the window it
  takes the gesture from, SDL3 reports it, and the Flatpak's sdl2-compat drops the event (SDL2 has none), so Moonlight
  never lifted the fingers on the PC. src/moonlight-touch, preloaded into Moonlight, turns a canceled finger into a lifted
  one (installed per user by overdrive-flatpaks).
- The Surface's camera and microphone on the PC during a session from the Surface, on demand only (surface-av): the
  camera and its light come on while an app has the PC's virtual camera open, the microphone while an app records from
  "Surface Microphone". Verified with a reader on the PC: black, then the Surface's camera in 3 s, off 5 s after; the
  microphone on and off, the Surface's listener gone.
- First call: the camera was black (WirePlumber, restarted on the Surface, no longer linked a stream of unknown kind to
  the camera: the stream now says it is video; the Surface's end is killed by pid when the camera stops), the
  microphone showed twice (the tunnel itself is now "Surface Microphone": idle, it is corked on the Surface), and the
  PC's sound went to the Surface over Bluetooth headphones (Sunshine's sink made default: set back in Extended Display).
  tools/pc-companion/touch-test.html shows fingers the PC thinks are down.

## 2026-11-10

**Streaming from the PC**
- The touch fix of 11-07 did not work: tested with a virtual touch screen on the tablet (uinput) and touch-test.html on
  the PC, KWin sends Moonlight neither an "up" nor a cancel for the fingers it takes for a gesture (two of the three
  reach Moonlight first), Moonlight gets no focus or visibility event when the desktop changes, and the watch was lost
  when Moonlight restarted SDL. src/moonlight-touch now keeps the fingers that are down and lifts on the PC those gone
  quiet: two or more quiet for half a second, any quiet for 150 ms when a new one comes, and a finger whose id comes down
  again; the watch is put back whenever SDL starts. Verified: after a swipe to the tablet's desktop and back the PC has
  no finger left down, taps work, a 2.5 s long press stays down.
- The on-screen keyboard's repeated letters came from the same stuck fingers: typing by touch gives one letter per tap.
- Extended Display: the on-screen keyboard was cut on both sides (sized for the monitor, centred on the Surface): for the
  session it does not fill the screen width, and it fits. Verified on the Surface's screen.
- Sound: Sunshine records whatever sink is the default (a PC sink chosen in Extended Display played on the Surface too)
  and at the end puts back the default it found at its own start (Bluetooth headphones were lost). Extended Display now
  pins Sunshine's recording to its silent sink when a PC sink is chosen and to the chosen Sunshine sink otherwise, and
  the sink in use before the session comes back at the end. Verified by switching sinks during a session.
- A stream hung in the portal and Sunshine killed itself; the portal had replaced its restore token meanwhile, and KDE
  asked again for remote control at every start. surface-screen-token puts the user's existing grant back in Sunshine's
  file (before it starts and before every stream).
- Windows between the Surface and the monitor: Meta+Shift+Down/Up and a swipe in from the Surface's right edge (KWin
  script on the PC). Verified both ways.
- Camera app: the two "crashes" of 11-07 were KWin closing it as not responding: the camera service went away under the
  preview and stopping it (set_state on the window's thread) waited in pipewiresrc's negotiation. The preview now stops
  on a thread. Verified on the tablet: camera service killed under the app, the window kept answering.
- Moonlight "crashed" twice during the tests: the touch library was overwritten in place while Moonlight ran (the
  image's install writes a new file and renames it, as the tests now do).
- Moonlight's "Optimize mouse for remote desktop" turned on on the tablet: the pen lands where it touches (taps at 25%
  and 75% of the Surface landed at 0.250 and 0.750 on the PC).
- Cameras in browsers (tools/camera-test, Firefox 159 and Chromium 157 on the tablet): after the front camera the rear one
  gave no frames, in every size. The front camera kept running until WirePlumber suspended its idle node (5 s) and the
  rear one cannot be configured meanwhile (libcamera resets the links of both ImgUs: "Device or resource busy"). Camera
  nodes are now suspended at once (wireplumber 91-surface-overdrive-camera-suspend): switching works 0.3 s apart, both
  ways, and the camera light goes off sooner. A libcamera patch resetting only the camera's own ImgU was tried and
  dropped: with both ImgUs configured the second one gave no frames and stuck the cameras until a restart.
  Firefox's default size for a page that asks for none is now 1280x960 (it got 2560x1920 at 8 fps).
- Cameras in Chromium and other apps without wishes got the largest picture (2560x1920 at 12 fps): libcamera now offers
  every size, the lightest first (patch 0048: front 1280x960, rear 1536x1152, then up to the full sensor; 1280x720 last
  on the front camera only). The camera app picks its own size from the profile instead of the first offered. Verified:
  Chromium with no constraints 1280x720 at about 21 fps on the front camera, the app still at 2560x1920 / 2048x1536.
- Chromium got the rear camera only once ("no more input formats" the second time): the frame rate PipeWire's libcamera
  plugin offers (our patch 0001) came from the camera's frame duration limits, which follow the sensor mode of the last
  stream (rear: 15 fps before, 30 after). It is now worked out once per node (PipeWire patch 0005). Verified: Chromium and
  Firefox, both cameras, every size, in a row.
- overdrive-flatpaks failed at every boot: an app of the image missing on the tablet (kcalc) was taken from Fedora's
  OCI remote, whose authenticator needs a session bus ("Cannot autolaunch D-Bus without X11 $DISPLAY"), and the whole
  preinstall failed. It now tries again with the OCI remotes disabled for the time it takes (the app comes from
  Flathub), and puts them back in any case. The Fedora 44 runtimes pinned by Kinoite's installer and used by nothing
  are unpinned and removed (2 GB back on the tablet). Verified: the service finishes, kcalc installed, fedora enabled.
- Kernel dumps in EFI variables (printk.always_kmsg_dump=Y, kept on the tablet to find why it sometimes powers off by
  itself) were never archived: Fedora 45's SELinux policy denies systemd-pstore its per-boot directories, and the
  variables of the 11-08 shutdown were left in the firmware's small store. systemd-pstore now writes them to the
  journal (pstore.conf.d, Storage=journal): journalctl -b -1 -t systemd-pstore. The 17 variables left were removed by
  hand (their copy failed: efivarfs files cannot be copied with cp; they held an ordinary shutdown log).
- Camera app: with the preview stopping on a thread, a camera switch could configure the next camera while the previous
  one still ran (EBUSY, back only after the 5 s watchdog); it now waits for the old preview to stop. Verified: three
  switches in a row, no EBUSY.
- Update guard: the health watch remembers the image in use and the problems it had at its last check; on the first check
  after an update, a fix that worked before and no longer does brings a notification "The update to <version> broke
  something" with "Go back" (rpm-ostree rollback, administrator password, the previous image starts at the next restart)
  and "Show fixes". Never by itself, once per image. Tried on the tablet with a faked previous image and the NFC service
  stopped: the notification came with both buttons (not pressed).
- Discover showed "Update Issue" at every start: it checks for updates twice and refreshes the firmware metadata (LVFS)
  twice; fwupd refuses the second download within 1.5 s and Discover showed the refusal as an error. Discover is rebuilt
  with that refusal ignored (ci/patch_discover.py, every subpackage, as they require one another at one version).
  Verified on the tablet: no error at start nor after Refresh. Listed in docs/UPSTREAM-WORKAROUNDS.md, the new list of
  patches for other projects' bugs (with how to tell they are fixed and what to remove).
- Discover listed most apps twice, Fedora's without an icon: Kinoite has Fedora's OCI remote next to Flathub, in the
  system installation and again in the user's. overdrive-flatpaks makes it --no-enumerate once per installation: its
  apps are no longer offered (Flathub has them, unfiltered on Kinoite 45), the apps installed from it keep updating.
  Verified in Discover: each app once, with its icon; the installed Fedora apps still listed.
- surface-av: counting the opens of the virtual camera from inotify was wrong a second way: inotify merges two identical
  events in a row, so two closes counted as one and the Surface's camera stayed on (found by a new unit test,
  tests/test_surface_av.py). /proc is now the count (Chromium's video capture process can be read there; tried), and
  inotify only says when to look again. Verified live: two app sessions in a row, on and off each time.
- overdrive-nfcd asked for the power profile with a busctl at every poll cycle (about every 2 s): 0.5% of a core on
  the tablet. Cached for 15 s: 65 ms of CPU in 2 minutes instead of about 590.
- CI: Fedora 45 only (bootstrap.sh, ci/local-build.sh and the docs too). The unit tests failed on CI, which has no
  flatpak: overdrive-flatpaks' new reads ran the real command (now a command that cannot run reads as no output).
- Docs: the README described a design phase, ARCHITECTURE Rust daemons, cosign and a series-check job that were never
  built: README rewritten, ARCHITECTURE opens with how it is built today, FEATURES brought up to date.
- Panels: with Desktop the main panel goes to the left on the Surface and back to the bottom of the monitor at the end,
  each remembering its last position and thickness. The user's wallpaper on every screen. Verified with a Desktop session.

## 2026-11-03

**Fedora 45 and Plasma 6.8** (the tablet now runs the :45 image)
- KWin 6.8: the rotation effect builds again (paintScreen returns bool, SceneView takes the render device); the nightly
  builds had failed since 2026-10-31.
- The PIN/pattern pad laid the login and lock screens out forever (a whole core, no touch): Plasma 6.8 added a row to the
  column of the prompts, and the pad took its own box for the action buttons. The other parts are now found around the
  box. Lock screen changes, dimmed on-screen keyboard (moved to /usr/share/kwin) and the Flatpak service (no
  dbus-run-session in Fedora 45) work with 6.8. Verified on the tablet: pattern at the login after a reboot.

**Camera app instead of Kamoso**
- Kamoso, GNOME Snapshot and Plasma Camera were tried on the tablet: all three encode video on the processor (2560x1920:
  Kamoso under 1 fps in Theora, Plasma Camera 8.6 fps at 230% CPU, Snapshot 12 fps at 275%). The image's own app encodes
  on the graphics chip (19.7 fps in a dim room, limited by the exposure, at 15% CPU), so it replaces Kamoso (removed once
  by overdrive-flatpaks, no longer preinstalled).
- The app redone like a phone camera (after Plasma Camera's look): full-window preview, translucent control bar (right in
  landscape, bottom in portrait), one shutter for photo (white) and video (red), Photo | Video switch, timer 3/10 s, rule
  of thirds grid, a gallery inside the app (swipe, play videos, open elsewhere, move to the trash), and a settings panel
  with the picture size and the adjustments of the Cameras page (live) plus photo and video quality.

**Front camera: hardware temporal denoise** (libcamera 0039)
- The ImgU's TNR3 is set from the tuning (no processor cost): in good light still areas lose about half their grain and
  most of the colour blotches. It stops while the scene moves (judged from the 3A grid at equal brightness) and is off in
  low light, where it left ghosts of moving hands and the software filter already removes the grain without any.
- Only the picture size chosen in the Cameras page and bigger ones are offered: Kamoso took 1280x960 as soon as it was
  on offer. A WebRTC call in Firefox (640x480) ran at 25 fps sent and received, no frame dropped.

## 2026-10-29

**Fixed (cameras for video calls and every application, verified on the tablet with a development build)**
- The front camera offered only 2560x1920 (with a profile of 2560) or 1152x864 and up: a browser got 4.9 MP to scale
  down itself. Each camera now offers the picture size chosen in the Cameras page first (Kamoso takes it) and the other
  sizes, among which a browser picks 1280x960 for a call (libcamera 0036, PipeWire 0003: the plugin put the size closest
  to 640x480 first, it now puts the camera's default first). Firefox asking for 1280x720 gets 1280x960 and crops it:
  27 fps, camera service 21-24% of a core, Firefox about 40%. 1280x720 itself is not offered: Kamoso took it whatever
  came first (libcamera 0038).
- Only sizes that show the whole picture are offered: the ImgU's main output cannot scale, so a size the BDS cannot reach
  from the sensor came out cropped. Measured from pictures: front 1152x864 to 2048x1536 zoomed 1.06-1.18x, 640x480
  1.78x; now front 2560x1920 and 1280x960 (whole sensor), rear 1536x1152 to 3200x2400.
- Colours in browsers: applications decode the YUV with a matrix of their own whatever the stream declares (measured with
  the sensor's test pattern, the screen against both decodes of the same frame): Firefox BT.601 at every size, Kamoso
  BT.709 even with BT.601 declared. The colour conversion now goes by size (libcamera 0038): picture sizes keep BT.709
  (Kamoso), the call sizes get BT.601 (browsers); Firefox's colours now match the camera's.
- The front camera comes first: a browser's camera prompt offered the rear one (libcamera registers the cameras from the
  last receiver to the first now).
- The front camera ran at 28.6 fps instead of 30, and its exposures were 4.8% longer than asked (10 ms lasted 10.5 ms,
  so the flicker avoidance missed 50 Hz lights): the OV5693 driver reported the pixel rate of the MIPI link (167.68 MHz)
  instead of the 160 MHz that drives the sensor (kernel patch ov5693/0002, like ov8865/0003 for the rear). The auto
  exposure also never made frames shorter than the sensor's default blanking; the shortest is now a 30 fps frame
  (libcamera 0037).

## 2026-10-28

**Fixed (verified on the tablet from a test install)**
- Lock screen with the PIN or pattern pad: the media controls (a player, also one of a phone or PC through KDE
  Connect) were left out of the room given to the pad and were drawn over the Sleep / Switch User / Restart buttons.
  The pad now counts every other item next to it: the controls sit between the pad and the buttons.

**Fixed (Sound and EQ page, with a finger; verified on the tablet from a test install)**
- A drop-down list is not modal in Qt Quick: a touch outside it closed it *and* went on to what lay under it. A finger
  that missed the list by a few pixels, or tapped beside it to close it, moved the slider underneath (reproduced: the
  speakers' pre-amplifier jumped to -16.5 dB), so it took several taps to get anything done. Every drop-down list of our
  pages, and of the Plasma pages inside them (Port of the sound devices...), is now modal without dimming: a touch
  outside only closes it (`kcm/common/qml/Bars.qml`, which every page already uses).
- Modal, a list no longer closed with a second touch on its own button (the owner liked that): it now closes on any touch
  outside the list, its button included.
- Sliders of our pages acted only once let go: each value waited for the slider to rest and then started a new
  overdrivectl (half a second on the tablet). The Sound page now sends every value at once to a long-running
  `overdrivectl audio serve` (new `kcm.stream`), one at a time with only the newest waiting, with PipeWire's node ids
  remembered: about 70 ms a value instead of 500, and the stored value follows the finger while it is held
  (verified: -6.5, -5.5, -4.0, -3.0, -2.0 dB while dragging). The camera page sends at once too, one value on its
  way at a time. Plasma's own volume slider was already live.
- The equalizer measured through the air (`tools/dev/eq_measure.py`: 28 tones from 80 Hz to 14 kHz played by the speakers
  and recorded by the tablet's microphone, reference set against a set with -9 dB at 500 Hz, +9 dB at 2 kHz, -6 dB at
  7 kHz): from 300 Hz to 10 kHz the measured change follows the computed one within 0.3 dB on nearly every tone (two
  runs). Below 200 Hz the speakers give almost nothing (the same set measured twice differs by up to 7 dB), at 2 kHz
  the room and speaker have a notch, and 11-14 kHz catches distortion harmonics of the boosted tones.
- The band type showed "Peak" for every band (band 1 is a low shelf): the list of types changes with the band and puts
  the selector back on its first entry after its index was worked out. Same for "Settings for" and the camera page's
  lists; the index is now set once the list is in.
- The page read the state every 4 s even with its window in the background (overdrivectl, a third of a second of
  processor each time) and made the lists of the profiles again each time: now only while the window is in front, and
  nothing is redrawn when nothing changed.
- The audio route service took ~9% of a core while something played: it reacted to every change of every program's
  stream ("sink-input" matched "sink") and read the whole PipeWire graph twice each time. Now it ignores streams,
  gathers a burst of events into one look, and reads the graph only when a device is made again: 55 ms of processor in
  21 s of YouTube instead of about 2 s.
- Equalizer: bands 9 and 10 (12 and 14 kHz) lay on top of each other on the graph; the top bands are now 7, 11 and
  16 kHz (untouched bands at the old places move by themselves; at 0 dB they do nothing either way). The frequency
  slider is logarithmic like the graph (60 Hz was in the first 2% of a linear 20-20000 Hz slider). The reset arrow of
  the width (Q) of a shelf goes back to 0.71, its default, instead of 1.

**Added (Software Update page)**
- "What Changed" now lists the changes of Surface Overdrive between the image in use and the other one (or what an
  update waiting for the restart brings), newest first, from the commit each image was built from (its
  `org.surfaceoverdrive.source-sha` label, the history asked from GitHub; without network it says so), and then the
  packages as before.
- The page scrolls as one column: the update settings of Plasma used to sit fixed under the scrolling part, which cut
  the "What Changed" button in half.
- Problem report: the host name is taken out only as a whole word; a tablet called "Surface" turned every "Surface
  Overdrive" of the log into "<host> Overdrive". Export, import, undo and refusal of foreign or broken files tried on
  the tablet.

**Changed**
- No "Raise maximum volume" (Plasma's 150%): the image has its own volume boost with a limiter, inside the sound device,
  and the two together only add distortion and wear to the small speakers. plasma-pa is rebuilt from Fedora's SRPM
  (`ci/build_plasma_pa.sh`, `ci/patch_plasma_pa.py`): the switch is gone from the volume popup of the panel (its bottom
  strip held only that) and from "Configure Volume Controls", and every place that read the setting reads 100%, so a
  switch turned on before cannot keep the 150% out of sight. Verified on the tablet from a test install.

**Added**
- No user picture on the lock screen, the login screen and the shutdown screen, only the name, in the same place
  (`ci/patch_plasma_defaults.py noface`: UserDelegate.qml of org.kde.breeze.components, used by all three). The
  picture can still be set in System Settings; the launcher (Kickoff, compiled into its plugin) still shows it.
- Default panel of a new desktop: bottom, centred, dodge windows, translucent, floating (`patch_plasma_defaults.py
  panel`, appended to Plasma's default panel template).

## 2026-10-27

**Fixed (night: front camera in low light, patches 0033/0034, tried on the tablet in a dim and a dark room)**
- Exposure: the flicker avoidance rounded the exposure time down to a multiple of 10 ms and made up for it with gain:
  17 ms became 10 ms at gain 1.7, and the grain of a dim room is the gain. It now rounds to the nearest multiple and
  lowers the gain instead. Dim room, same light: 40 ms at gain 1 instead of 10 ms at gain 1.7.
- Denoise in the dark: noise put nearly every block a little over the motion threshold, and widening each to its
  neighbours switched the temporal average off almost everywhere. In the dark (from the exposure x gain of the frame)
  the thresholds are 2 and 4 times the median noise and only clearly moving blocks widen. Offline, 40 still frames
  at gain 2 (2560x1920): flicker 1.41 -> 0.88 (raw 2.00); in a dark room (60 ms, gain 7.9): 2.44 raw -> 0.81.
- Frame rate in the dark at 2560x1920: the filter took 26-32 ms a frame and the stream fell to 17 fps with gaps of up
  to 58 ms. Above 2.6 MP the spatial smoothing and the chroma pass run only when frames are long (exposure >= 45 ms,
  where they fit); otherwise XNR3 alone does the chroma.
- Digital gain (0034): in a dark room the sensor was at its limits (60 ms, gain 7.9) and the picture had a mean luma of
  36 of 255. The digital gain the auto exposure asks for is now applied with the white balance gains (at most 3x,
  smoothed): mean luma 71. The statistics are taken before those gains, so the exposure loop is unaffected.
- On battery the "balanced" profile kept the processor in power saving: front camera at 2560x1920 24.6 fps there,
  28.7 with "performance". New user service overdrive-camera-boost holds the performance profile while a camera node
  streams (power-profiles-daemon HoldProfile, tuned-ppd), event-driven (pw-dump --monitor: no polling, no CPU at
  rest), released when the camera stops. Verified: performance while the camera app runs, balanced-battery after.
- Lens shading at high gain (0035): the corners, lifted up to 2.5x for the lens, showed the grain most in the dark.
  From a total gain of 2 to 8 the brightness part of the correction goes down to 60%; its colour part stays. Checked
  in a lit room only (no change there, as intended); not yet seen in the dark.
- Tried and dropped: the ImgU's Bayer denoiser in the dark (grain 1.0 -> 2.1-2.6 with any setting).

**Fixed (evening)**
- Cameras page: after a change of size the preview could stay off ("The camera preview stopped"): it started while the
  camera service was still bringing the cameras back, found none and ended for good. It now tries again, once a
  second, six times. The preview is scaled on the GPU (vapostproc) instead of in software: at 3200x2400, 74% of a core
  before, about 15-20% now, same frame rate. Tried on the tablet: three size changes in a row, the preview back each time.
- Camera app rewritten around a zero-copy preview: GStreamer draws into the window with qml6glsink (the first version
  copied every frame through Python into a QVideoFrame: 18% of a core, now 1%). The real cause of the lag: the preview
  froze after four frames, every time, and the watchdog restarted it every 6-7 s. A tee with an appsink for photos next
  to the video sink starved the camera of buffers. Photos are now a copy of the frame going to the preview at the tap.
  Looks like a phone camera: preview over the whole window left of a dark bar with a round shutter, a record button
  (red dot, red square while recording), switch camera, and the last photo or video as a thumbnail that opens it.
  Verified on the tablet: no freeze in 25 s, photos and videos saved, thumbnails shown.

**Fixed (afternoon, patches 0031/0032 and PipeWire 0002, tried on the tablet with cam only)**
- Purple flash on a change of size: the first frame the ImgU puts out after a session at another size is magenta,
  striped garbage, and the temporal denoiser carried it into the next frames. The first frames of a session are checked
  and garbage or blank ones are marked as errors (no denoiser reference); the PipeWire plugin skips frames marked so.
- Fade-in from black at every start: since 0029 black is luma 16, and the blank-frame checks still looked for 0, so the
  denoiser was seeded with the black second frame. Blank is now luma <= 17.
- Temporal denoise follows the light (exposure x gain): light averaging and no spatial smoothing in daylight (the
  "filtered" look and the trails on the rear), full strength in a dim room; motion thresholds as before in good light.
- Low light (0031, not yet tried in the dark): exposures up to 60 ms with a longer frame before more gain (front).

- Wallpaper page listed some wallpapers twice ("Waterfall" twice): the screen-sized copies made by the wallpaper service
  were packages in ~/.local/share/wallpapers, which Plasma lists. They now go to ~/.local/share/surface-overdrive/
  wallpapers; copies in the old place are made again there when in use and removed otherwise.
- CI: the base images are pulled with retries before the build (a cut download from quay.io's CDN failed a build).


**Fixed (night, found by stressing the camera app on the tablet)**
- The wallpaper service asked `kscreen-doctor` for the screen size at every check; it crashed once at the start of a
  session (a crash report in the journal). The size now comes from the kernel: the native mode of the connected eDP
  panel in /sys/class/drm (orientation does not matter there: long and short side).
- Boot: the initramfs we regenerate (for Plymouth) was 240 MB, 150 of them firmware of NVIDIA and AMD graphics cards
  the Surface Go does not have; the firmware read it for about 12 s at every boot (systemd-analyze: loader 15 s of a
  50 s boot). dracut now leaves out nouveau, amdgpu and radeon.
- Stopping a recording right after starting it froze the app ("Not Responding"): EOS sent to a camera source that had
  not delivered a frame yet blocks, and it was sent on the window's thread. EOS now goes out on a thread of its own, a
  recording stopped before its first frame is thrown away (it was a 0-byte file), a second tap while saving does
  nothing, and a video that does not finish within ten seconds is closed anyway. Closing the window while recording
  keeps the video (verified: 11 s, H.264 + AAC, playable).
- No camera in the app when the camera service had started before the login gave it the devices (it does not look
  again by itself): the app looks again every 2 s, restarts the camera service once, and only then says so.
- After a burst of six camera switches the front camera ran without frames until the camera service restarted.
  Switches are now one a second at most, and a preview without frames for 5 s is started again (the second time with
  the camera service restarted).
- Started outside Plasma (no platform theme) the buttons had no icons: Breeze is set when no icon theme is.
- A stall of the preview during a recording would have stopped the preview for good (it cannot start again while a
  recording holds the camera): the watchdog leaves the camera alone while recording, and the preview is started again
  when a recording ends if it is not running.
- Taking a photo encoded the full-size JPEG on the window's thread (up to a second at 7.7 MP, the window frozen):
  now on a thread of its own, the file name taken at once (a burst of four in one second: four files) and the file
  written aside and renamed, so a half-written photo never shows in the folder.

**Added (evening)**
- Camera app (`overdrive-camera`, "Camera" in the menu; `src/overdrive/cameraapp.py` + `.qml`, PySide6 and GStreamer):
  preview scaled on the GPU (`vapostproc`) and shown by Qt, mirrored for the front camera; photos from the full-size
  frame (JPEG, ~/Pictures/Camera); videos on a second stream of the same camera, H.264 on the GPU (`vah264enc`) with
  AAC sound in MP4 (~/Videos). The size is the one the Cameras page chooses. Verified on the tablet, front at 2560x1920
  in the evening: 23.9 s recorded in 23.9 s (579 frames, 24.3 fps, AAC 48 kHz stereo), the whole system at 117% of
  400% while recording (Kamoso's software Theora alone took over 100% and its videos played too fast); switching to the
  rear (3200x2400) works.

**Added (afternoon)**
- RPM Fusion's `intel-media-driver` replaces Fedora's `libva-intel-media-driver` in the image, for H.264 and HEVC
  encoding on the GPU (Fedora's build has neither; on the tablet only VA-API JPEG worked, and the HD 615 has no VP8/VP9
  encoder). It installs in `/usr/lib64/dri-nonfree`, which Fedora's libva searches first. The RPM Fusion repositories
  are used during the build only. Tried in a Fedora 44 container: signed package, key from the release package.

**Fixed (afternoon)**
- Front camera grain at 4.9 MP (patch `0030`). The motion detector of the temporal filter used the median block
  difference as its first threshold, so half of a still picture counted as a little moving and, widened by one block,
  nearly all of it: at 2592x1944 (gain 1.3) the flicker of still pixels went down by only 18%. Thresholds are now 1.5
  and 3 times the median; moving areas are smoothed in space at every size (it was left out above 2.6 MP while the
  filter ran in bands). Offline, 40 frames at 2592x1944: flicker 1.91 -> 1.31 (raw 2.34), grain 0.86 -> 0.56; the
  100 frames of a person moving at 1152x864 give the same trail (0.74). On the tablet: 24.3 fps at 2560x1920 (26
  before), 59% of a core; 1152x864 unchanged (28.9 fps, 44%). The owner had set "maximum" grain removal on the
  23 October Cameras page (`tnr 12 16`), which with the new filter left trails and lag; back to the default.
- The new bench `build/tnrbench/benchcur.cpp` is extracted from ipu3.cpp itself, so offline numbers are the real filter.

**Added**
- Rear camera, tried and dropped: full resolution at 30 fps (kernel patch `ov8865/0005`, removed again). The full
  resolution modes clock the sensor array at 144 MHz (15 fps); at 288 MHz the sensor did deliver 29.9 fps, but the
  pictures came out broken (stripes, lines cut short). Raising the sensor's MIPI pixel clock as well (divider 4, 5 or
  6 instead of 8) gave no frames at all or black ones at 25-35 fps. The rear stays at 15 fps above 1536x1152 and 30 fps
  at 1536x1152.

**Fixed**
- Camera colours read wrong in every application (patch `0029`). The ImgU used the kernel's default colour conversion,
  which gives full-range analogue YUV (V = 0.877 (R - Y)), and the pipeline declared no colour space, so GStreamer (and
  Kamoso, which ignores a declared one anyway) read it as limited-range BT.709: blacks crushed, whites clipped, red 57%
  too strong. The owner saw pink skin and red grain on the front camera at 4.9 MP. The IPA now programs limited-range
  BT.709 and the pipeline declares it. The bias of the conversion is in 1/32 of an 8-bit level (measured: 512 adds
  exactly 16). In Kamoso, same scene: wall saturation 0.157 -> 0.120 (the phone: 0.097), black cloth 29 -> 35, colour
  noise on a white ceiling -12%. Both cameras; the rear's black lamp base lost its red cast.
- Front camera tone curve: contrast 0.45 -> 0.7 (blacks lifted once they were no longer crushed by the wrong decoding).
  The owner's profile had gamma 1.55, contrast 0.65 and shadows 0.35, set to make up for the crushed blacks; they were
  taken out on the tablet (copy in /var/tmp/art/ov5693.profile.before-csc).

## 2026-10-25

**Fixed (evening)**
- Temporal denoise on one thread (patch `0028`). The frame was cut into up to four bands filtered in parallel; on the
  Surface Go (two cores, four threads) that only added CPU. Measured with `cam`, steady state, per stream: front
  1152x864 76% of a core with four bands, 43% with one (the filter itself 8.5 ms a frame, the camera without it 13%);
  2592x1944 26 fps with one band, 13 with two; rear 3264x2448 15 fps with one, 9 with two. In Kamoso the camera service
  went from about 1.6 cores to 35% of one (preview, front, evening light). `LIBCAMERA_IPU3_TNR_THREADS` brings the bands
  back for measuring. Tried and dropped: filtering a copy of the frame in ordinary memory (no faster).
- The PipeWire camera plugin offers at most 30 fps. The front camera reported 60 at 1152x864 but delivers about 29.
- Health check: a missing camera now comes with its cause when the IPA refused the tuning file (the algorithm it did not
  know, and the command that sets the file aside).
- CI: the image push retry used `podman push --retry`, which the runner's podman does not know, so every push failed.

**Known limits (evening)**
- Kamoso videos at 1152x864 and above play too fast. Kamoso records Theora in software through `camerabin`, which
  numbers the frames instead of keeping their times when the encoder falls behind. Reproduced on the tablet with a test
  pattern and no camera at all: 10 s became 10 s at 640x480 and 4.3 s at 1152x864 (Theora manages about 13 fps there).
  The camera's own timestamps are right (checked with `pipewiresrc`). Kamoso itself uses one full core while recording.

**Added**
- Front camera: XNR3 of the ImgU turned on for chroma (new IPA algorithm `NoiseReduction`, patch `0026`; key `xnr3` in
  the tuning file and the live profile). The kernel leaves XNR3 at alpha 2047 and strength 0, which does nothing; earlier
  tries with "strong" values did nothing either, because alpha is the inverse of the filter's sigma (Intel's CSS:
  1024 * 32 / sigma). Measured by switching it on in the middle of one stream on a static scene: chroma blotches -25% in
  the shadows and -45% in the midtones at full resolution, -10-15% binned, colours and detail unchanged; the red and green
  dots in dark areas are gone. XNR3 acts on chroma only on the firmware's video binaries. Also measured and left as they
  are: CHNR (wider filters wash out pale colours), the Bayer denoiser (does not act at daylight gains, breaks the picture
  pushed further), a stronger software temporal filter (-10-25% luma grain at full resolution but smears motion). The
  luma grain left is the sensor's.
- Temporal denoise rewritten (patch `0028`), after the owner saw a trail behind a moving hand and the grain coming
  back while moving: motion is judged per 4x4 block (noise cancels out in a block, a soft moving edge does not), the
  block map is widened by one block and interpolated between block centres (no steps), the thresholds follow the noise
  of each frame, and moving areas are smoothed in space (a 3x3 mean, by at most 3 levels) instead of passing raw.
  Measured offline on the same 100 raw frames of a person moving: trail 0.74 against 1.94 for the per-pixel filter,
  grain on moving areas 0.49 against 0.79, on still ones 0.32 against 0.35.
  A first version of it cost up to six times the CPU of the old filter (the owner saw the frame rate collapse and
  glitches): the kernels are now SSSE3 (16 pixels at a time, plain loops as a fallback), the motion is measured on
  every second row, histogram and block map are built in parallel, and the spatial part is left out above 2.6
  megapixels. Measured on the tablet (frames per second, filter on): front 28.6 / 28.6 / 26.6 / 22.3 at 1152, 1536,
  2048 and 2560 wide (the old filter: 28.6 and 19.6 at 1152 and 2560), rear 30.1 at 1536 and 13.8 of 15 at 3200, with
  less CPU than the old filter at every size. 150-frame runs at every size: no broken frame, no step at block edges.
  With Kamoso showing the front camera the system is 69% idle.
- Front camera: stronger temporal denoise by default (24/18 instead of 48/12, patch `0027`; superseded by `0028`). Tried in Kamoso from the tablet with a virtual touchscreen, late afternoon light (20-30 ms, gain 1.1-1.3): the
  grain of flat areas in the preview drops by about a third, pictures show 5-10% less grain with the same detail. The
  "Grain removal" control of the Cameras page shows each camera's own default.

**Fixed**
- Kamoso listed every camera twice when the cameras' WirePlumber instance ran without the configuration that takes the
  cameras away from the main one (on a system where only part of the change was in place): the instance now starts only
  when that file is there.

**Verified**
- Rear camera stress test (`tools/dev/rear_stress.sh`, every frame checked for black, flat or frozen): 40 start/stop at every
  size, 15 size changes through the camera service, two applications at once, rear and front in turn, 10 minutes at
  30.0 fps with steady PipeWire memory, no crash and no kernel error. Suspend and resume with the camera streaming (in
  Kamoso and in the Cameras page): the stream goes on after the resume and the cameras open again. Both cameras at once is
  not possible (libcamera's IPU3 pipeline: the second gets no frames, the first goes on). `gst-launch pipewiresrc` run
  from ssh sometimes did not find the camera ("target not found"): without a media type the stream was not matched with
  video nodes; the test script states it.

**Fixed**
- Changing a camera's picture size in the Cameras page no longer takes the sound away (Plasma showed "Built-in Audio
  Analog Stereo") nor leaves the preview glitching: the cameras have a WirePlumber instance of their own
  (`wireplumber@video-capture`, the main one runs with `hardware.video-capture` disabled), the page restarts only that
  one and waits until the cameras are back (1.5 s) before starting the preview again. Verified on the tablet with a
  virtual touchscreen: ten size changes in a row on both cameras, every one clean, the sound nodes untouched.
- Videos recorded with Kamoso: 6 frames in 18 seconds, with a frame every 2^31 seconds. PipeWire's libcamera plugin
  offered no frame rate at all, and GStreamer then fixed the smallest one it could. The plugin is now rebuilt with a
  frame rate (patch `patches/pipewire/0001`; a fixed rate, since GStreamer left a range unfixed at 3200x2400 and the stream failed, built by `ci/build_spa_libcamera.sh`). Recording
  stays slow on this processor (Theora in software: about 10 frames a second at 1152x864, 2-3 at 2048x1536).

**Changed**
- Both cameras retuned for their look, against phone pictures of the same room, in every stream size (verified by the
  owner in Kamoso: "the colours are exactly as I wanted"). The colour matrices measured on a laptop screen are gone: they
  made real things far too saturated (a light blue wall turquoise, skin red or pink, hair purple) and raised the colour
  noise by a quarter. A small hand-made matrix turns reds a little towards yellow instead (skin hue 10-14 -> 17-22
  degrees, the phone's 21). Black level per channel and per sensor mode (dark cloth was magenta on the front camera,
  blue-cyan on the rear one), gamma 1.5 with an S curve (contrast 0.45), mean target 0.20. No data from Windows: the
  front camera's lens shading is our own table, which on the same scene did as well as the Windows one of the
  previous project.

## 2026-10-24

**Added**
- One wallpaper everywhere (verified on the tablet, the login screen photographed after switching to it): when the wallpaper
  of the desktop changes, the lock screen and the login screen get it too, in the variant the desktop shows (Fedora's look is
  Breeze Dark, so F44 is the blue one). The login screen runs as its own user and cannot read the home folder: the user
  service sends the two screen-sized JPEGs to `/usr/libexec/overdrive/login-wallpaper` (polkit, no password for
  administrators: rule in `/usr/share/polkit-1/rules.d`), which decodes them, writes them again into
  `/var/lib/surface-overdrive/login-wallpaper` and points `/etc/plasmalogin.conf` at them (the login screen reads its
  wallpaper from that file only, not from `plasmalogin.conf.d`). A lock screen wallpaper chosen on its own stays until the
  desktop one changes again.

**Fixed**
- Password prompt in tablet mode (verified on the tablet, driven through a virtual touchscreen): the on-screen keyboard now
  opens with the prompt (KWin script `overdrive_prompt_keyboard`; KWin shows it only after a touch on a field), and it is
  drawn over the windows (`OverlayVirtualKeyboardOnWindows`): when the prompt closed, KWin shrank the window behind it to
  make room and left it in the top half of the screen. Our pages also take the focus off text fields before an action that
  asks for the password.
- Serial number in "About this System": shown in its line (dots, an eye to show it, a button to copy it) instead of
  Plasma's dialog, which opened off centre inside our page.
- Cameras start without the flash and the green tint (verified after a reboot, in Kamoso and in the Cameras page):
  - Sensor delays (patch `0011`): a new exposure or gain shows in the frame after the one it was written in, on both
    sensors (measured by logging the controls pushed and the brightness of every frame). The delay of 2 made the AE judge
    one frame at every change with the old values, so it overshot and bounced, seen as a flash in the first two seconds.
  - White balance start (patch `0024`): it started from gains of 1, the sensor's own green, until a frame bright enough
    to measure; it now starts from the last session, or the middle of the locus, and moves towards a new estimate
    instead of jumping. The AE weighed the channels with the blue and green gains swapped (upstream bug), fixed too.
  - Memory across reboots (patch `0025`): the settled exposure and white balance are kept in
    `~/.local/state/surface-overdrive/camera/<sensor>.exposure|white-balance`, so the first picture after a reboot starts
    from them.
- Nightly build: the registry of the base image answered 503 for a few minutes and the build failed in 15 s.
  `ci/detect.sh` now asks once (not twice), without listing the tags, and tries again up to five times.
- Splash screen after logging in back (the `/etc/xdg/ksplashrc` that turned it off is gone): without it the Surface did
  not look faster, only blank for a moment.

## 2026-10-18

**Added**
- Rear camera calibrated with our own measurements (tools in `tools/calib`). The laptop screen is the light source, driven
  from the PC (`screen.py`: a page that shows the colour it is told), which makes every measurement repeatable:
  - Black level per sensor mode (patch `0022`): the ImgU's optical black counts about twice the sensor's codes, so the
    pedestal of 16 is written as 34 (full resolution) and 30 (2x2 binned). Too little left part of the pedestal in, which
    the lens shading gains blew up in the corners: up to +11% red in the 3200x2400 mode, where Kamoso takes pictures.
  - Lens shading: brightness from paper on the screen showing white with the camera pressed against it, colour from a
    matt white sheet lit from the front by a window (`lsc_colour.py`). Light leaving backlit paper at a slant is warmer,
    which made the corners 8% too red and left a pink centre in pictures (+34% to +42% red); now about +5%. Checked in
    every stream size (`shading_probe.py`).
  - Colour matrix from the 24 colours of the chart shown one at a time on the whole screen and measured on the optical
    axis (`ccm_screen.py`), saturated colours dimmed so they do not clip.
  - White balance held to the line of real lights (patch `0023`, "locus" in the tuning file): a dual white LED desk lamp at
    its five settings, daylight and the screen's D65 white. The grey world estimate can no longer drift towards green or
    magenta; some room for greenish LED and fluorescent lights.
  - sRGB tone curve (`curve: srgb`) with lower exposure targets. The default nearly linear curve, read as sRGB, made
    pictures about twice as saturated as an iPhone's of the same scene.
- Apps of the image: Xournal++ and Kamoso preinstalled, KMines, Elisa and KolourPaint removed
  (`overdrive-flatpaks.service`: `flatpak preinstall` from `/usr/share/flatpak/preinstall.d`, and a list of apps removed
  once, so that one installed again by hand stays).

**Verified**
- The nightly image of 2026-10-18 came to the tablet through Discover and booted: the whole update path works.

**Open**
- The colour matrix still turns orange towards red on real objects (a screen emits three narrow lights, real surfaces
  reflect broad ones); a printed reference chart would settle it. Front camera not calibrated yet. Kamoso restarts the
  camera for every picture (blurred or dark shots). Tablet mode of our own (Plasma 6.7 only enlarges the tray icons).

## 2026-10-15

**Added**
- Unlock with a PIN or a pattern (nine dots), chosen in Settings > Screen Locking ("Unlock with: Password only / PIN /
  Pattern", set twice, confirmed with the password through polkit). The pad shows on the lock screen (after idle and
  after sleep) and on the login screen (cold start): a keypad that turns 4x3 in landscape so Sleep/Restart/Shut Down keep
  their place, or the dots. "Use Password" switches to the field. The password works everywhere as before; sudo, polkit
  and the wallet never take the PIN. Five wrong codes leave the password only until it is used once.
  How: `pam_exec` line in front of the password check of the "kde" and "plasmalogin" PAM services (`ci/patch_pam.py`),
  scrypt hash in `/var/lib/surface-overdrive/unlock/<user>`, Plasma's lock screen patched in the image, the login
  screen rebuilt from Fedora's package with the pad (`ci/build_login.sh`; QML is compiled into it).
- Pad, second version: while the pad is in use the face of the user goes away, the name stays above the pad and the
  whole column moves up into its place, so the classic 3x4 keypad fits in landscape too. A PIN is tried at its last
  digit (no Enter key; the length is kept next to the hash), also when a new PIN is typed the second time in Settings.
  The dots take touches through a pointer handler: the login screen does not turn touches into mouse events.
- Pad, third version: the keys and dots are sized from the height between the name and the actions (and at most four fifths
  of the screen width), so the keypad and the grid are as big as the screen allows, landscape and upright like a phone;
  Sleep/Restart/... stay at the bottom; "Use Password" moved to the bottom row, between the keyboard button and the battery.
- Screen Locking page: the dialog that sets a PIN or a pattern is a plain modal dialog (the Kirigami one scrolled sideways
  under a finger, moving the pad), its keys sized to the window; the page scrolls when the window is short; an old message
  goes away when a new change starts; leaving the page no longer leaves Plasma's form pointing at ours. Stress-tested with
  dozens of quick taps, cancelled password prompts, mismatched second entries, landscape and upright.
- On-screen keyboard no longer dimmed behind a password prompt (polkit): KWin's dim screen effect leaves the input method
  window alone (`ci/patch_dimscreen.py`).
- No splash screen after logging in (`/etc/xdg/ksplashrc`): the desktop shows as it is drawn instead of behind the KDE logo.
- "Show the Surface fixes" in the health notification opens Software Update: System Settings was started inside the oneshot
  service and stopped with it, and the button worked for two minutes only.

**Fixed (unlock)**
- A right PIN or pattern could be refused on the login screen after wrong tries: SELinux lets the login screen create and
  write files in the state directory but not replace, delete or write files made by the session, and that error turned the
  right code into a failure. Each side now counts in its own file, written in place; a right code always lets the user in.
- The face of the user came back behind the pad after a wrong try on the login screen (it dims the list itself).
- "Use Password" in the bottom row took a finger tap twice (touch, then the mouse click made from it) and switched straight
  back: one switch per half second.
- The lock screen's keyboard button hides while the pad is in use (nothing to type; the keyboard it opened covered the pad),
  and a keyboard left open by the password field goes away when the pad comes back.
- Unlock trail in the journal: "screen locked/unlocked" (overdrive-osk-guard) and "pattern|PIN accepted for <user> on
  <screen>" (overdrive-unlock, auth facility), so that every unlock can be told apart (a code, or else the password).
  Added after an unlock nobody could account for; random taps, swipes and wrong passwords on the locked screen (150 actions)
  never unlocked it.
- Fedora 45: libcamera 0.7.2 dropped the request argument of the CIO2 queueBuffer(); adapted in
  `patches/libcamera/since-0.7.2/`, which `ci/build_libcamera.sh` applies only from that version on (the F44 series is
  unchanged). Compiled locally against 0.7.2-3.fc45.
- `curl -L ccccri.github.io|bash` (repo `ccccri/ccccri.github.io`, a Pages page that runs `bootstrap.sh`).

**Fixed**
- `bootstrap.sh` piped from curl: mokutil read the one-time password from the script instead of the keyboard; the
  "Enroll MOK" steps were printed also when no key was imported.

**Verified**
- Reinstall from scratch: Kinoite 44 wiped and installed again, bootstrap, one reboot: every check green on the CI image.
- PIN and pattern on the lock screen (right, wrong, block after five, password after the block), login with the PIN
  through the rebuilt login screen, setting a PIN from the page.

## 2026-10-14

**Added**
- Own screen rotation animation (`kwin-effect/rotation`, KWin's Transform effect with fixes): no noise, no cropped
  picture, no black corners or bands; the turn runs at its speed and only the fade waits for the desktop.
- Screen-sized copies of the default wallpaper in the image, and `overdrive-wallpaper` (user service) that does the same
  for any big wallpaper the user picks, desktop and lock screen. Found with a fake accelerometer
  (`tools/dev/fake_sensor.py`): Plasma decoded the 4096x4096 JPEG XL wallpaper (1 s) at every turn.
- CI skips the build quietly while the signing secrets are not set (no red runs, Issues or mails).
- Software Update: the System Image section says where updates come from; the duplicate "System image" check is gone.

**Inherited code (libcamera patches) reviewed**
- Live profile reader: the change detection overflowed a 64-bit integer (mtime in ns x 7); values from the profile
  files were used without bounds. Now: finite numbers only, every value bounded where it is read and clamped to its own
  range where it is used (patch 0021). Streamed with a profile full of absurd values: no crash, 14.7 fps.
- Comments that pointed at the Windows calibration and the old CPF tool reworded: the lens shading and colour matrix
  code takes our own calibration (none is shipped yet).
- Reviewed and kept: crash fixes (0005), black level (0003), colour matrices (0004), lens shading (0006), autofocus (0001).

## 2026-10-09

**Added**
- Software Update: *Repair* button on failing checks (audio, cameras, NFC), a *System Image* section (image in use and
  previous, What Changed, Go Back, Undo), *Export / Import Surface Settings* (one file, with undo) and *Report a Problem*
  (scrubbed log file in Documents plus a prefilled GitHub issue).
- Lock screen: Restart, Shut Down and Log Out next to Sleep and Switch User, each confirmed by a second tap; while the
  on-screen keyboard is open the same actions sit in the strip under it.
- ov8865: true pixel rate for the full-resolution modes (144 MHz, measured 15.0 fps); the binned mode stays 72 MHz.
- Software grain removal of the cameras rewritten (table look-up, rows split over the processors), byte-identical output:
  3200x2400 from 11 to 13.1 fps.
- Builds use half of the processors (`OVERDRIVE_JOBS`): a full build at full speed once froze the desktop.

**Bugs found and fixed**
- Settings import hung on a file that never ends (`/dev/zero`), could leave half the settings written when one write
  failed, and accepted files of the right shape with wrong content. Now: regular files only, bounded read, content checks,
  everything put back on a failed write.
- "Cancel" of an image waiting for the restart ran `rpm-ostree cleanup --pending`, which after a Go Back would have deleted
  the previous image. Replaced by *Undo*, which swaps the two images back and never touches a waiting update.
- Failing checks were below the fold: they now come first and open by themselves; a repair says that it worked.
- With a finger, the on-screen keyboard covered the lock screen actions (found while testing Restart by touch).
- System Settings died with a Wayland protocol error ("tablet_added") when running through the sidebar fast: the Drawing
  Tablet page loads Plasma's page half a second late.
- Camera page: the More menu opened where the mouse pointer last was (anywhere, with a finger); it opens at its button.
- Camera page: the -50/-5/+5/+50 focus buttons sent NaN (they read the button's own `focus` property).

**Changed after feedback**: (i) help buttons added and removed again (tooltips only); Auto-Rotate panel button added and
removed again (Display Configuration has Orientation: Automatic / Manual); KWin's rotation animation switched off and
back on; NFC above Accessibility; one microphone test (Plasma's).

## 2026-10-08

**Added**
- One sound device per real device: boost, 10-band equalizer, limiter and the microphone enhancement run as PipeWire filter
  graphs inside the built-in devices. Own LADSPA noise suppression on rnnoise. Left/right swap per output (on for the
  headphone jack). Sound profiles in the device row's "Profile" selector.
- Settings pages restyled after Plasma's (section headings, check boxes, slim tab buttons, standard scroll bars that stay).
  Cameras renamed *Embedded Cameras*; Power Management with the same tab buttons and one line of battery figures.
- Lock screen: the on-screen keyboard comes back on while locked (`overdrive-osk-guard`); a touch keeps the password field.

**Bugs found and fixed**
- The panel's keyboard button switched the on-screen keyboard off for good, also on the lock screen.
- Touch on the lock screen hid the password field the moment the finger lifted.
- AirPlay receivers on the network (a Mac) were listed as outputs that cannot play; choosing one silenced the tablet
  (`pipewire-config-raop` removed). The sound card profile "Off" made the speakers vanish (no longer offered).
- Plasma sub-pages (Rename Devices, Advanced Power Settings) opened squeezed with no way back; Launch Info Center did
  nothing (the System Settings wrapper renamed it); NFC and camera icons fell back to the generic one.
- Equalizer handles could be dragged out of the graph; the page grew wider than narrow windows.
- An out-of-range sensor rate froze the gyroscope; commands failed on invalid arguments or a damaged settings file; camera
  preset ids could point outside the preset folder.

## 2026-10-07 and before

Image, kernel modules, libcamera, NFC daemon and notifier, health monitor, overdrivectl and polkit helper, first versions
of the settings pages, CI workflow, bootstrap script. See `git log`.

## Not fully verified

- *Report a Problem*: the report file and the browser step are checked; GitHub asks to sign in first on the tablet.
- Lock screen actions with a real finger on the real lock screen (simulated touch does not reach it; seen by the user).
- Camera colours (own calibration not done) and the one-frame brightness glitch at camera start.
- The CI workflow has never run.
