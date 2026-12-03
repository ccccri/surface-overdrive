import json
import unittest

from overdrive import camboost


def node(oid, name, state=None):
    info = {"props": {"node.name": name}}
    if state:
        info["state"] = state
    return {"id": oid, "type": "PipeWire:Interface:Node", "info": info}


def dump(objs):
    return json.dumps(objs, indent=2) + "\n"


class CameraWatchTest(unittest.TestCase):
    def test_running_camera_and_back(self):
        w = camboost.CameraWatch()
        self.assertFalse(w.feed(dump([node(5, "libcamera_input.__SB_.PCI0.LNK1", "suspended"), node(6, "alsa_output.x", "running")])))
        # an update carries only what changed: no props
        self.assertTrue(w.feed(dump([{"id": 5, "type": "PipeWire:Interface:Node", "info": {"state": "running"}}])))
        self.assertFalse(w.feed(dump([{"id": 5, "type": "PipeWire:Interface:Node", "info": {"state": "idle"}}])))

    def test_removed_node_stops_counting(self):
        w = camboost.CameraWatch()
        self.assertTrue(w.feed(dump([node(7, "libcamera_input.__SB_.PCI0.LNK0", "running")])))
        self.assertFalse(w.feed(dump([{"id": 7, "type": "PipeWire:Interface:Node", "info": None}])))

    def test_output_in_pieces(self):
        w = camboost.CameraWatch()
        text = dump([node(5, "libcamera_input.__SB_.PCI0.LNK1", "running")])
        lines = text.splitlines(keepends=True)
        for line in lines[:-1]:
            self.assertFalse(w.feed(line))
        self.assertTrue(w.feed(lines[-1]))


    def test_output_cut_anywhere(self):
        """The service feeds whatever the pipe gave, cut at any byte: every cut of two dumps gives the same answer."""
        text = dump([node(5, "libcamera_input.__SB_.PCI0.LNK1", "suspended")]) + \
            dump([{"id": 5, "type": "PipeWire:Interface:Node", "info": {"state": "running"}}])
        for cut in range(1, len(text)):
            w = camboost.CameraWatch()
            w.feed(text[:cut])
            self.assertTrue(w.feed(text[cut:]), "cut at %d" % cut)
        for size in (1, 7, 64):
            w = camboost.CameraWatch()
            for i in range(0, len(text), size):
                last = w.feed(text[i:i + size])
            self.assertTrue(last, "pieces of %d" % size)



class FakeTimers:
    def __init__(self):
        self.pending = {}
        self.next = 1

    def schedule(self, seconds, fn):
        handle, self.next = self.next, self.next + 1
        self.pending[handle] = (seconds, fn)
        return handle

    def cancel(self, handle):
        del self.pending[handle]

    def fire_all(self):
        for handle, (_, fn) in list(self.pending.items()):
            del self.pending[handle]
            fn()


class LingerTest(unittest.TestCase):
    def make(self):
        self.calls = []
        self.timers = FakeTimers()
        return camboost.Linger(lambda: self.calls.append("hold"), lambda: self.calls.append("release"),
                               self.timers.schedule, self.timers.cancel, linger=20)

    def test_holds_at_once_and_releases_after_the_linger(self):
        lg = self.make()
        lg.update(True)
        self.assertEqual(self.calls, ["hold"])
        lg.update(False)
        self.assertEqual(self.calls, ["hold"])                  # not yet
        self.assertEqual([s for s, _ in self.timers.pending.values()], [20])
        self.timers.fire_all()
        self.assertEqual(self.calls, ["hold", "release"])

    def test_fifty_quick_restarts_switch_the_profile_once(self):
        """The storm of 2026-12-03: a stream opened and closed fifty times in a row."""
        lg = self.make()
        for _ in range(50):
            lg.update(True)
            lg.update(False)
        self.assertEqual(self.calls, ["hold"])
        self.assertEqual(len(self.timers.pending), 1)
        self.timers.fire_all()
        self.assertEqual(self.calls, ["hold", "release"])

    def test_repeated_events_do_not_reschedule(self):
        lg = self.make()
        lg.update(True)
        lg.update(True)
        lg.update(False)
        lg.update(False)
        self.assertEqual(self.calls, ["hold"])
        self.assertEqual(len(self.timers.pending), 1)

    def test_nothing_when_no_camera_ever_ran(self):
        lg = self.make()
        lg.update(False)
        self.assertEqual((self.calls, self.timers.pending), ([], {}))

    def test_stop_releases_a_pending_hold(self):
        lg = self.make()
        lg.update(True)
        lg.update(False)
        lg.stop()
        self.assertEqual(self.calls, ["hold", "release"])
        self.assertEqual(self.timers.pending, {})
        lg.stop()
        self.assertEqual(self.calls, ["hold", "release"])

if __name__ == "__main__":
    unittest.main()
