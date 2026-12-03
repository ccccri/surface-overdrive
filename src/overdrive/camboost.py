"""overdrive-camera-boost: the "performance" power profile while a built-in camera streams.

On battery the system runs the "balanced" profile, which keeps the processor in power saving (energy preference
balance_power), and the camera pipeline does part of its work on the processor (the temporal denoiser): the front
camera at 2560x1920 gave 24.6 frames a second there and 28.7 with "performance" (measured 2026-10-27), the filter took
twice as long. While a camera node of PipeWire runs, this service holds the "performance" profile through
power-profiles-daemon's HoldProfile (tuned-ppd on Fedora), the way games do; the hold ends when the camera stops (or
when this service ends: the daemon drops the holds of a connection that goes away). The profile the user chose comes
back by itself.

The hold outlives the camera by LINGER seconds. Every change of profile is expensive on this system: TuneD 2.28 adds a
bootloader unit to every profile on bootc systems, so each switch runs rpm-ostree and bootc, remounts the root file system
and logs SELinux denials. A camera that stops and starts again at once (an app switching cameras or modes, or a test that
opened and closed a stream fifty times in a minute) switched the profile every time; that storm left the tablet without an
answer to ssh until it was forced off (2026-12-03). With the linger, quick restarts keep the hold and cost nothing.
"""
import codecs
import json
import os
import subprocess
import sys

BUS_NAME = "net.hadess.PowerProfiles"
OBJECT = "/net/hadess/PowerProfiles"
APP_ID = "org.surfaceoverdrive.CameraBoost"
LINGER = 20                     # seconds the profile stays held after the last camera stopped


class Linger:
    """When to hold and release, given the camera's state: hold at once, release only after LINGER quiet seconds.
    schedule(seconds, fn) returns a handle for cancel(handle); hold() and release() talk to the daemon."""

    def __init__(self, hold, release, schedule, cancel, linger=LINGER):
        self._hold, self._release = hold, release
        self._schedule, self._cancel = schedule, cancel
        self.linger = linger
        self.held = False
        self._pending = None

    def update(self, running):
        if running:
            if self._pending is not None:
                self._cancel(self._pending)
                self._pending = None
            if not self.held:
                self.held = True
                self._hold()
        elif self.held and self._pending is None:
            self._pending = self._schedule(self.linger, self._fire)

    def _fire(self):
        self._pending = None
        self.held = False
        self._release()
        return False                 # a GLib timeout that ran once

    def stop(self):
        if self._pending is not None:
            self._cancel(self._pending)
            self._pending = None
        if self.held:
            self.held = False
            self._release()


class CameraWatch:
    """Which built-in camera nodes (libcamera) run, from the stream of pw-dump --monitor: arrays of objects, each one
    complete the first time and then only what changed, with "info": null when the object goes away."""

    def __init__(self):
        self.cameras = set()        # ids of camera nodes
        self.running = set()        # ids of camera nodes that stream
        self._decoder = json.JSONDecoder()
        self._buffer = ""

    def feed(self, text):
        """Add output of pw-dump (any piece of it); returns True when a camera streams. The text is decoded only when a
        line closes a top-level array ("]" at the start of a line, as pw-dump writes it): the first dump is large."""
        self._buffer += text
        # the text may be any piece of the output, cut anywhere: the closing line is looked for where it can have arrived
        tail = self._buffer[-(len(text) + 2):]
        if not (tail.startswith("]") or "\n]" in tail):
            return bool(self.running)
        while True:
            start = self._buffer.find("[")
            if start < 0:
                self._buffer = ""
                break
            try:
                objs, end = self._decoder.raw_decode(self._buffer, start)
            except ValueError:
                self._buffer = self._buffer[start:]
                break
            self._buffer = self._buffer[end:]
            for obj in objs if isinstance(objs, list) else []:
                self._update(obj)
        return bool(self.running)

    def _update(self, obj):
        oid = obj.get("id")
        info = obj.get("info")
        if info is None:
            self.cameras.discard(oid)
            self.running.discard(oid)
            return
        if not str(obj.get("type", "")).endswith("Node"):
            return
        name = (info.get("props") or {}).get("node.name")
        if name is not None:
            if str(name).startswith("libcamera_input"):
                self.cameras.add(oid)
            else:
                self.cameras.discard(oid)
        if oid in self.cameras and "state" in info:
            if info["state"] == "running":
                self.running.add(oid)
            else:
                self.running.discard(oid)


def main():
    from gi.repository import Gio, GLib

    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    state = {"cookie": None}

    def hold():
        try:
            res = bus.call_sync(BUS_NAME, OBJECT, BUS_NAME, "HoldProfile",
                                GLib.Variant("(sss)", ("performance", "A camera is in use", APP_ID)),
                                GLib.VariantType("(u)"), Gio.DBusCallFlags.NONE, 5000, None)
            state["cookie"] = res.unpack()[0]
            print("camera in use: performance profile held", flush=True)
        except GLib.Error as exc:
            print("cannot hold the performance profile: %s" % exc.message, flush=True)
            state["cookie"] = 0          # do not ask again until the camera stops

    def release():
        cookie, state["cookie"] = state["cookie"], None
        if not cookie:
            return
        try:
            bus.call_sync(BUS_NAME, OBJECT, BUS_NAME, "ReleaseProfile", GLib.Variant("(u)", (cookie,)),
                          None, Gio.DBusCallFlags.NONE, 5000, None)
            print("camera stopped: profile released", flush=True)
        except GLib.Error as exc:
            print("cannot release the profile: %s" % exc.message, flush=True)

    def on_released(_conn, _sender, _path, _iface, _signal, params):
        # the daemon dropped the hold (the user picked another profile): do not hold again until the camera stops
        if state["cookie"] and params.unpack()[0] == state["cookie"]:
            state["cookie"] = 0

    bus.signal_subscribe(BUS_NAME, BUS_NAME, "ProfileReleased", OBJECT, None, Gio.DBusSignalFlags.NONE, on_released)

    watch = CameraWatch()

    def hold_once():
        if state["cookie"] is None:
            hold()

    linger = Linger(hold_once, release, GLib.timeout_add_seconds, GLib.source_remove)
    # Everything pw-dump has written is taken at each wake-up, straight from the pipe. Reading one line per wake-up
    # through Python's buffered file left the rest of a chunk in that buffer, unseen until PipeWire said something else:
    # the profile was then held or released one event late (found reading the code, 2026-11-15).
    proc = subprocess.Popen(["pw-dump", "--monitor", "--no-colors"], stdout=subprocess.PIPE)
    fd = proc.stdout.fileno()
    os.set_blocking(fd, False)
    decode = codecs.getincrementaldecoder("utf-8")("replace").decode

    def on_output(_source, _condition):
        try:
            data = os.read(fd, 1 << 16)
        except BlockingIOError:
            return True
        if not data:
            loop.quit()                  # PipeWire went away: systemd starts the service again
            return False
        linger.update(watch.feed(decode(data)))
        return True

    loop = GLib.MainLoop()
    GLib.io_add_watch(fd, GLib.PRIORITY_DEFAULT, GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR, on_output)
    try:
        loop.run()
    finally:
        linger.stop()
        release()
        proc.terminate()
    return 1                             # ended only when PipeWire went away


if __name__ == "__main__":
    sys.exit(main())
