"""The hardware-free parts of the infrared bridge (ir/irframe.h), compiled and run."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

IR = Path(__file__).resolve().parents[1] / "ir"

HARNESS = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "irframe.h"
int main(int argc, char **argv)
{
    static uint8_t src[IR_STRIDE * IR_HEIGHT], dst[IR_WIDTH * IR_HEIGHT];
    if (!strcmp(argv[1], "unpack")) {
        if (fread(src, 1, sizeof src, stdin) != sizeof src)
            return 1;
        ir_unpack(src, dst);
        fwrite(dst, 1, sizeof dst, stdout);
    } else {
        int mean = atoi(argv[2]), e = atoi(argv[3]), g = atoi(argv[4]);
        int changed = ir_auto(mean, &e, &g);
        printf("%d %d %d\n", changed, e, g);
    }
    return 0;
}
"""


def pack(rows):
    """Rows of 640 ten-bit values in the IPU3's packing: 25 pixels in 32 bytes."""
    out = bytearray()
    for row in rows:
        line = bytearray()
        for start in range(0, 650, 25):
            word = 0
            for i, v in enumerate(row[start:start + 25]):
                word |= v << (10 * i)
            line += word.to_bytes(32, "little")
        out += line
    return bytes(out)


@unittest.skipUnless(shutil.which("gcc"), "needs gcc")
class IrFrameTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        src = Path(cls.dir.name) / "harness.c"
        src.write_text(HARNESS)
        cls.exe = Path(cls.dir.name) / "harness"
        subprocess.run(["gcc", "-Wall", "-Werror", "-I", str(IR), "-o", str(cls.exe), str(src)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def auto(self, mean, exposure, gain):
        out = subprocess.run([str(self.exe), "auto", str(mean), str(exposure), str(gain)], check=True,
                             capture_output=True, text=True).stdout.split()
        return int(out[0]), int(out[1]), int(out[2])

    def test_unpack_every_pixel(self):
        rows = [[(x * 7 + y * 3) % 1024 for x in range(640)] for y in range(480)]
        got = subprocess.run([str(self.exe), "unpack"], input=pack(rows), check=True, capture_output=True).stdout
        self.assertEqual(got, bytes(v >> 2 for row in rows for v in row))

    def test_good_level_is_left_alone(self):
        self.assertEqual(self.auto(90, 300, 100), (0, 300, 100))

    def test_dark_raises_gain_in_bounded_steps(self):
        self.assertEqual(self.auto(5, 300, 100), (1, 300, 300))
        self.assertEqual(self.auto(5, 300, 1023), (0, 300, 1023))

    def test_bright_lowers_gain_then_exposure(self):
        changed, exposure, gain = self.auto(250, 300, 100)
        self.assertEqual((changed, exposure), (1, 300))
        self.assertLess(gain, 100)
        changed, exposure, gain = self.auto(250, 300, 16)
        self.assertEqual((changed, gain), (1, 16))
        self.assertLess(exposure, 300)
        self.assertGreaterEqual(self.auto(255, 20, 16)[1], 20)


if __name__ == "__main__":
    unittest.main()
