"""Face unlock: Gaze (github.com/GunduLabs/gaze) with the infrared camera (ir/), like Windows Hello.

Off until the owner turns it on, with the switch at the top of Gaze's page in System Settings (ci/patch_gaze.py kcm) or
`overdrivectl face on`. "On" sets Gaze up for the Surface
(SETTINGS), starts its daemon and puts it on Plasma's lock and login screens with Gaze's own tool (gaze-kde-pam, which can
take it all back), and on sudo and the administrator prompts (polkit) with a block of our own (the owner, 2026-12-10); the
password and the PIN or pattern keep working everywhere.

The infrared bridge (overdrive-irbridge) runs whether face unlock is on or not: it also gives every app an infrared camera.
"""
import json
import os
import re
import subprocess
import sys
import tomllib

DAEMON_SERVICE = "gazed.service"
BRIDGE_SERVICE = "overdrive-irbridge.service"
PAM_TOOL = "/usr/bin/gaze-kde-pam"
DAEMON = "/usr/bin/gazed"
HELPER = "/usr/libexec/overdrive/face"
CONFIG = "/etc/gaze/config.toml"
LOGIN_STACK = "plasmalogin"             # /etc/pam.d/plasmalogin does not exist in the image: it is Gaze's copy of /usr/lib/pam.d's
LOGIN_FLAG = "/etc/gaze/login-enabled"  # written by gaze-kde-pam enable-login
BRIDGE_STATE = "/run/overdrive-irbridge.json"
# which SETTINGS a configuration has; when the image brings new ones, they are applied once at the next start of gazed
STAMP = "/etc/gaze/surface-overdrive-settings"
SETTINGS_VERSION = "5"

# The infrared camera alone (D-033), with Gaze's small recognizer (D-037, 2026-12-19). The front camera is left out: on this
# tablet the two cannot stream at the same time (team/KNOWLEDGE.md), so every check switched cameras; with "fallback_on_dark"
# the infrared camera already decided alone in the dark, so the front camera never raised the floor, only the time.
# The recognizer is w600k_mbf: 50 ms a frame on the Pentium against 635 ms of the large one, and on the LFW photos the two
# accept a stranger about equally rarely at 0.5 (1 in 850 000 and 1 in 750 000 pairs; tools/dev/bench/lfw). So every unlock can wait for
# all the checks: the infrared liveness model, eyes open and on the tablet. Templates are sealed with the TPM.
SETTINGS = {
    "cameras": {
        "rgb": "",                                    # no front camera (see above)
        "ir": "/dev/video42",                         # the bridge's node only root can feed
        "ir_source_marker": "/run/surface_ir_bridge_dev",
        "ir_source_driver": "ipu3-cio2",
        "emitter_enabled": False,                     # the bridge drives the LED (Gaze's emitter profile cannot)
        # one camera after the other: both sit on the same image unit, and a camera being set up while the other runs
        # gets "Device or resource busy" (image/rootfs/.../91-surface-overdrive-camera-suspend.conf)
        "parallel_capture": "never",
    },
    "security": {"level": "custom", "detector": "standard", "recognizer": "standard",
                 "rgb_threshold": 0.5, "ir_threshold": 0.5, "hybrid_policy": "fallback_on_dark"},
    "auth": {"require_attention": True},              # eyes open and on the tablet
    "liveness": {"enabled": True, "ir_model": True},  # photo and screen checks, the infrared one included
    "storage": {"encrypt_templates": True},           # faces sealed with the TPM
}

ON = (("systemctl", "enable", DAEMON_SERVICE),
      ("systemctl", "restart", DAEMON_SERVICE),       # restart: it reads the settings at start
      (PAM_TOOL, "enable", "--force"),
      (PAM_TOOL, "enable-login"))
OFF = ((PAM_TOOL, "disable-login"),
       (PAM_TOOL, "disable"),
       ("systemctl", "disable", "--now", DAEMON_SERVICE))


# sudo and the administrator prompts: Gaze first, the password stack after it. The faillock check comes first so a locked
# account stays locked. polkit reads its stack at each prompt, so nothing needs a restart.
UNLOCK_CHECK = "/usr/libexec/overdrive/unlock-check"   # in every login stack of ours (ci/patch_pam.py)
ADMIN_STACKS = ("sudo", "polkit-1")
PAM_DIR = "/etc/pam.d"
VENDOR_PAM_DIR = "/usr/lib/pam.d"
ADMIN_BEGIN = "# BEGIN surface-overdrive gaze (removed by: overdrivectl face off)"
ADMIN_END = "# END surface-overdrive gaze"
ADMIN_BLOCK = (ADMIN_BEGIN + "\n"
               "-auth       requisite                                    pam_faillock.so    preauth\n"
               # over ssh Gaze would print "Please look at the camera", then refuse: skip it there
               "-auth       [success=1 default=ignore]                   pam_exec.so quiet /usr/libexec/overdrive/over-ssh\n"
               "-auth       [success=done default=ignore]                pam_gaze.so\n" + ADMIN_END + "\n")
# a stack copied from /usr/lib/pam.d by us: removed again when face unlock goes off, so that updates reach it
ADMIN_COPIED = "/etc/gaze/surface-overdrive-copied-%s"


def without_admin_block(text):
    """The stack without our block (and unchanged when it has none)."""
    lines, out, inside = text.splitlines(keepends=True), [], False
    for line in lines:
        if line.rstrip("\n") == ADMIN_BEGIN:
            inside = True
        elif inside and line.rstrip("\n") == ADMIN_END:
            inside = False
        elif not inside:
            out.append(line)
    return "".join(out)


def with_admin_block(text):
    """Our block right before the first auth line; ValueError when the stack has none."""
    lines = without_admin_block(text).splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.split()[:1] in (["auth"], ["-auth"]):
            return "".join(lines[:i]) + ADMIN_BLOCK + "".join(lines[i:])
    raise ValueError("no auth line")


def _read(path):
    with open(path) as f:
        return f.read()


def _write(path, text):
    tmp = path + ".overdrive-new"
    with open(tmp, "w") as f:
        f.write(text)
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def admin_on(pam_dir=PAM_DIR, vendor=VENDOR_PAM_DIR, copied=ADMIN_COPIED, exists=os.path.exists, read=_read,
             write=_write):
    """Gaze on sudo and polkit. A stack only in /usr/lib is copied to /etc (and remembered); raises OSError/ValueError."""
    for name in ADMIN_STACKS:
        path = os.path.join(pam_dir, name)
        if not exists(path) or exists(copied % name):
            write(copied % name, "")
            text = read(os.path.join(vendor, name))
        else:
            text = read(path)
        write(path, with_admin_block(text))


def admin_off(pam_dir=PAM_DIR, copied=ADMIN_COPIED, exists=os.path.exists, read=_read, write=_write, remove=os.remove):
    """Our block out of sudo and polkit, our copies removed. Returns what failed."""
    failed = []
    for name in ADMIN_STACKS:
        path = os.path.join(pam_dir, name)
        try:
            if exists(copied % name):
                if exists(path):
                    remove(path)
                remove(copied % name)
            elif exists(path):
                text = read(path)
                if ADMIN_BEGIN in text:
                    write(path, without_admin_block(text))
        except OSError as e:
            failed.append("%s: %s" % (path, e))
    return failed


def _run(args):
    return subprocess.run(args, capture_output=True, text=True)


# ---- Gaze's configuration: our keys set in place, the rest of the file (and what the owner set in Gaze's page) kept

def _toml_value(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    return json.dumps(value)  # a TOML basic string: JSON's escapes are TOML's


def _key_line(key):
    return re.compile(r"^\s*%s\s*=" % re.escape(key))


def set_toml(text, settings):
    """`text` with every key of `settings` ({section: {key: value}}) set; raises ValueError when the result does not read back."""
    lines = text.splitlines(keepends=True)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    for section, values in settings.items():
        header = "[%s]" % section
        starts = [i for i, line in enumerate(lines) if line.strip() == header]
        if not starts:
            lines += ["\n", header + "\n"]
            starts = [len(lines) - 1]
        for key, value in values.items():
            start = starts[0]
            end = next((i for i in range(start + 1, len(lines)) if re.match(r"^\s*\[", lines[i])), len(lines))
            new = "%s = %s\n" % (key, _toml_value(value))
            found = next((i for i in range(start + 1, end) if _key_line(key).match(lines[i])), None)
            if found is None:
                last = end
                while last > start + 1 and not lines[last - 1].strip():
                    last -= 1                         # before the blank lines that end the section
                lines.insert(last, new)
                continue
            stop = found + 1
            if lines[found].split("=", 1)[1].strip().startswith("[") and "]" not in lines[found].split("=", 1)[1]:
                while stop < end and "]" not in lines[stop - 1]:
                    stop += 1                         # an array over several lines
            lines[found:stop] = [new]
    out = "".join(lines)
    try:
        parsed = tomllib.loads(out)
    except tomllib.TOMLDecodeError as e:
        raise ValueError("the configuration does not read back: %s" % e) from e
    for section, values in settings.items():
        for key, value in values.items():
            if parsed.get(section, {}).get(key) != value:
                raise ValueError("%s.%s does not read back" % (section, key))
    return out


def configure(path=CONFIG, stamp=STAMP):
    """Write SETTINGS into Gaze's configuration (root)."""
    with open(path) as f:
        text = set_toml(f.read(), SETTINGS)
    with open(path + ".new", "w") as f:
        f.write(text)
    os.chmod(path + ".new", 0o644)
    os.replace(path + ".new", path)
    if stamp:
        with open(stamp, "w") as f:
            f.write(SETTINGS_VERSION + "\n")


def settings_current(stamp=STAMP):
    try:
        with open(stamp) as f:
            return f.read().strip() == SETTINGS_VERSION
    except OSError:
        return False


# ---- on, off, state

def bridge_state(path=BRIDGE_STATE):
    """What the bridge measured at its last start of the camera: {"led": "on"|"dark"|"failed", "dark", "lit", ...} or {}."""
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def status(run=_run, exists=os.path.exists, bridge=bridge_state):
    """{"installed", "bridge", "daemon", "enabled", "led"}: readable without privileges."""
    active = lambda s: run(("systemctl", "is-active", s)).stdout.strip() == "active"
    return {"installed": exists(DAEMON), "bridge": active(BRIDGE_SERVICE), "daemon": active(DAEMON_SERVICE),
            "enabled": run(("systemctl", "is-enabled", DAEMON_SERVICE)).stdout.strip() == "enabled",
            "led": bridge().get("led", "")}


def disable(run=_run, admin=admin_off):
    """Every step is tried; returns the ones that failed."""
    return admin() + [" ".join(step) for step in OFF if run(step).returncode != 0]


def enable(run=_run, exists=os.path.exists, setup=configure, admin=admin_on, admin_back=admin_off):
    """Turn face unlock on, or leave it off: raises RuntimeError after taking back what was done."""
    if not exists(DAEMON):
        raise RuntimeError("Gaze is not in this image")
    try:
        setup()
    except (OSError, ValueError) as e:
        raise RuntimeError("cannot set up Gaze: %s" % e) from e
    for step in ON:
        done = run(step)
        if done.returncode != 0:
            disable(run, admin_back)
            raise RuntimeError("%s failed: %s" % (" ".join(step), (done.stderr or done.stdout).strip()))
    try:
        admin()
    except (OSError, ValueError) as e:
        disable(run, admin_back)
        raise RuntimeError("cannot put Gaze on sudo and polkit: %s" % e) from e


def drop_login_copy(pam_dir=PAM_DIR, vendor=VENDOR_PAM_DIR):
    """Gaze's copy of the login stack away, so that the next enable-login copies today's. gaze-kde-pam deletes it only while
    its note that it made the copy is there; without the note it took its block out, kept the old copy and put the block
    back: the login screen then ran without the lines of the new image (2026-12-20). Kept when somebody else wrote it."""
    path, source = os.path.join(pam_dir, LOGIN_STACK), os.path.join(vendor, LOGIN_STACK)
    if os.path.exists(path) and os.path.exists(source) and UNLOCK_CHECK in _read(path) and UNLOCK_CHECK in _read(source):
        os.remove(path)


def refresh(run=_run, exists=os.path.exists, current=settings_current, setup=configure, admin=admin_on, drop=drop_login_copy):
    """At each start of gazed (ExecStartPre, as root). Settings of a newer image are applied once. And Plasma's login stack
    ships in /usr while Gaze edits a copy of it in /etc, which would hide every later change an update brings: the copy is
    made anew from the current file. Returns the steps that failed."""
    failed = []
    if not current():
        try:
            setup()
        except (OSError, ValueError) as e:
            failed.append("settings: %s" % e)
    if exists(LOGIN_FLAG):
        if run(OFF[0]).returncode != 0:
            failed.append(" ".join(OFF[0]))
        try:
            drop()
        except OSError as e:
            failed.append("login stack: %s" % e)
        if run(ON[3]).returncode != 0:
            failed.append(" ".join(ON[3]))
        try:
            admin()             # our copy of polkit's stack made anew too, and sudo's after a package update
        except (OSError, ValueError) as e:
            failed.append("sudo/polkit: %s" % e)
    return failed


def command(argv, run=subprocess.run):
    """overdrivectl face [on|off]"""
    if not argv:
        print(json.dumps(status()))
        return 0
    if argv not in (["on"], ["off"]):
        print("usage: overdrivectl face [on|off]", file=sys.stderr)
        return 2
    return run(["pkexec", HELPER, argv[0]]).returncode


def helper_main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv == ["on"]:
        print("Starting; the first time Gaze downloads its models (a few minutes)...", flush=True)
        try:
            enable()
        except RuntimeError as e:
            print("error: %s" % e, file=sys.stderr)
            return 1
        print("Face unlock is on. Enroll your face in System Settings > Gaze (or: gaze add-face me); "
              "faces enrolled before a change of cameras or security level must be enrolled again.")
        return 0
    if argv in (["off"], ["refresh"]):
        failed = disable() if argv == ["off"] else refresh()
        for step in failed:
            print("warning: %s failed" % step, file=sys.stderr)
        return 1 if failed else 0
    print("usage: face on|off", file=sys.stderr)
    return 2
