import os
import tempfile
import unittest
import datetime

from overdrive import cameraapp


def node(name, sizes, fmt="NV12"):
    return {"type": "PipeWire:Interface:Node", "info": {"props": {"node.name": name},
            "params": {"EnumFormat": [{"format": fmt, "size": {"width": w, "height": h}} for w, h in sizes]}}}


class CamerasFromDump(unittest.TestCase):
    def test_both_cameras_with_their_first_size(self):
        dump = [node("libcamera_input.__SB_.PCI0.LNK1", [(2560, 1920), (2560, 1920)]),
                node("libcamera_input.__SB_.PCI0.LNK0", [(1536, 1152), (3200, 2400)]),
                node("alsa_input.pci", [])]
        cams = cameraapp.cameras_from_dump(dump, {})
        self.assertEqual(cams["front"]["size"], (2560, 1920))
        self.assertEqual(cams["rear"]["size"], (1536, 1152))
        self.assertEqual(cams["rear"]["node"], "libcamera_input.__SB_.PCI0.LNK0")

    def test_the_chosen_picture_size_not_the_first_offered(self):
        # libcamera offers the lightest size first (for browsers), 16:9 last; the app takes the size chosen in the Cameras page
        offered = [(1280, 960), (2560, 1920), (1280, 720)]
        self.assertEqual(cameraapp.picture_size(offered, 2560), (2560, 1920))
        self.assertEqual(cameraapp.picture_size(offered, 0), (1280, 960))
        self.assertEqual(cameraapp.picture_size(offered, 5000), (2560, 1920))
        dump = [node("libcamera_input.__SB_.PCI0.LNK1", offered)]
        self.assertEqual(cameraapp.cameras_from_dump(dump, {"front": 2560})["front"]["size"], (2560, 1920))

    def test_infrared_camera_in_grey(self):
        dump = [node("overdrive_ir_camera", [(640, 480)], fmt="GRAY8"), node("overdrive_ir_camera", [(640, 480)])]
        cams = cameraapp.cameras_from_dump(dump, {})
        self.assertEqual(cams["ir"], {"label": "Infrared", "node": "overdrive_ir_camera", "size": (640, 480), "format": "GRAY8"})

    def test_no_formats_no_camera(self):
        self.assertEqual(cameraapp.cameras_from_dump([node("libcamera_input.__SB_.PCI0.LNK1", [])], {}), {})
        self.assertEqual(cameraapp.cameras_from_dump(None, {}), {})


class PenButton(unittest.TestCase):
    def test_click_double_click_and_hold_are_the_shutter(self):
        for code in (196, 197, 198):                  # F18, F19, F20 (evdev + 8)
            self.assertTrue(cameraapp.is_pen_button(code))
        self.assertFalse(cameraapp.is_pen_button(198, autorepeat=True))
        self.assertFalse(cameraapp.is_pen_button(36))  # Return


class Sizes(unittest.TestCase):
    def test_preview_is_scaled_down_and_even(self):
        self.assertEqual(cameraapp.preview_size(2560, 1920), (1280, 960))
        self.assertEqual(cameraapp.preview_size(3200, 2400), (1280, 960))
        self.assertEqual(cameraapp.preview_size(1152, 864), (1152, 864))
        w, h = cameraapp.preview_size(2592, 1944)
        self.assertEqual((w % 2, h % 2), (0, 0))

    def test_bitrate(self):
        self.assertEqual(cameraapp.video_bitrate(2560, 1920), 12000)
        self.assertEqual(cameraapp.video_bitrate(1152, 864), 4000)


class Pipelines(unittest.TestCase):
    def test_record_uses_the_gpu_encoder_and_sound(self):
        d = cameraapp.record_description("n", 2560, 1920, "/tmp/a b.mp4")
        self.assertIn("vah264enc", d)
        self.assertIn("fdkaacenc", d)
        self.assertIn('location="/tmp/a b.mp4"', d)
        self.assertIn("pipewiresrc name=vsrc", d)               # end_of_stream finds the sources by these names
        self.assertIn("pulsesrc name=asrc", d)
        self.assertIn("fragment-duration=1000", d)   # a recording cut short still plays
        self.assertNotIn("pulsesrc", cameraapp.record_description("n", 2560, 1920, "/tmp/x.mp4", audio=False))

    def test_preview_has_both_sinks(self):
        d = cameraapp.preview_description("n", 2560, 1920)
        self.assertIn("qml6glsink name=preview", d)
        self.assertNotIn("tee", d)
        self.assertIn("glupload", d)


    def test_grey_is_converted_for_the_gpu_and_the_encoder(self):
        for d in (cameraapp.preview_description("n", 640, 480, fmt="GRAY8"),
                  cameraapp.record_description("n", 640, 480, "/tmp/x.mp4", fmt="GRAY8")):
            self.assertIn("format=GRAY8,width=640,height=480 ! videoconvert ! video/x-raw,format=NV12 !", d)
        self.assertNotIn("videoconvert", cameraapp.preview_description("n", 2560, 1920))


class OutputPath(unittest.TestCase):
    def test_never_overwrites(self):
        now = datetime.datetime(2026, 10, 26, 17, 0, 0)
        with tempfile.TemporaryDirectory() as d:
            first = cameraapp.output_path(d, "video", now)
            self.assertTrue(first.endswith("VID_2026-10-26_17-00-00.mp4"))
            open(first, "w").close()
            second = cameraapp.output_path(d, "video", now)
            self.assertNotEqual(first, second)
            self.assertTrue(cameraapp.output_path(d, "photo", now).endswith(".jpg"))


class Pause(unittest.TestCase):
    def test_when_nobody_can_see_the_picture(self):
        self.assertFalse(cameraapp.should_pause(True, False, False, 0))
        self.assertFalse(cameraapp.should_pause(False, False, False, 1))            # a moment out of sight: not yet
        self.assertTrue(cameraapp.should_pause(False, False, False, cameraapp.HIDDEN_SECONDS))
        self.assertTrue(cameraapp.should_pause(True, True, False, 0))               # the screen is locked
        self.assertFalse(cameraapp.should_pause(False, True, True, 60))             # never while recording


if __name__ == "__main__":
    unittest.main()
