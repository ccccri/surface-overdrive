"""Face unlock with the infrared camera: Gaze (github.com/GunduLabs/gaze) fed by the infrared bridge (ir/).

Off until the owner turns it on. "On" starts the bridge and Gaze's daemon and puts Gaze on Plasma's lock and login screens
with Gaze's own tool (gaze-kde-pam, which can take it all back); the password and the PIN or pattern keep working, and sudo
and polkit are never touched.
"""
import json
import os
import subprocess
import sys

SERVICES = ("overdrive-irbridge.service", "gazed.service")
PAM_TOOL = "/usr/bin/gaze-kde-pam"
DAEMON = "/usr/bin/gazed"
HELPER = "/usr/libexec/overdrive/face"
LOGIN_FLAG = "/etc/gaze/login-enabled"  # written by gaze-kde-pam enable-login

ON = (("systemctl", "enable", "--now", SERVICES[0]),
      ("systemctl", "enable", "--now", SERVICES[1]),
      (PAM_TOOL, "enable", "--force"),
      (PAM_TOOL, "enable-login"))
OFF = ((PAM_TOOL, "disable-login"),
       (PAM_TOOL, "disable"),
       ("systemctl", "disable", "--now", SERVICES[1]),
       ("systemctl", "disable", "--now", SERVICES[0]))


def _run(args):
    return subprocess.run(args, capture_output=True, text=True)


def status(run=_run, exists=os.path.exists):
    """{"installed", "bridge", "daemon", "enabled"}: readable without privileges."""
    bridge, daemon = (run(("systemctl", "is-active", s)).stdout.strip() == "active" for s in SERVICES)
    enabled = all(run(("systemctl", "is-enabled", s)).stdout.strip() == "enabled" for s in SERVICES)
    return {"installed": exists(DAEMON), "bridge": bridge, "daemon": daemon, "enabled": enabled}


def disable(run=_run):
    """Every step is tried; returns the ones that failed."""
    return [" ".join(step) for step in OFF if run(step).returncode != 0]


def enable(run=_run, exists=os.path.exists):
    """Turn face unlock on, or leave it off: raises RuntimeError after taking back what was done."""
    if not exists(DAEMON):
        raise RuntimeError("Gaze is not in this image")
    for step in ON:
        done = run(step)
        if done.returncode != 0:
            disable(run)
            raise RuntimeError("%s failed: %s" % (" ".join(step), (done.stderr or done.stdout).strip()))


def refresh(run=_run, exists=os.path.exists):
    """Plasma's login stack ships in /usr and Gaze edits a copy of it in /etc, which would hide every later change an update
    brings: at each start of gazed the copy is dropped and made again from the current file. Returns the steps that failed."""
    if not exists(LOGIN_FLAG):
        return []
    return [" ".join(step) for step in (OFF[0], ON[3]) if run(step).returncode != 0]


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
        print("Face unlock is on. Enroll your face: System Settings > Gaze Settings, or: gaze add-face me")
        return 0
    if argv in (["off"], ["refresh"]):
        failed = disable() if argv == ["off"] else refresh()
        for step in failed:
            print("warning: %s failed" % step, file=sys.stderr)
        return 1 if failed else 0
    print("usage: face on|off", file=sys.stderr)
    return 2
