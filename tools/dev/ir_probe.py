#!/usr/bin/env python3
"""Does the infrared LED of the Surface Go light? Streams the ov7251 and tries the sensor's strobe registers.

Run on the tablet as root, with media-ctl and v4l2-ctl next to this file or in PATH:  sudo python3 ir_probe.py
Only numbers (brightness per frame) are printed; the frames are deleted. Sensor registers are lost when the stream stops.
Register 0x3005 bit 3 = strobe pin output (Gaze's Surface Pro 4 profile), 0x3b81 = which frames strobe (mainline: 0xa5).
"""
import fcntl
import os
import shutil
import subprocess
import tempfile
import time

I2C_SLAVE_FORCE = 0x0706          # the address is claimed by the ov7251 driver, which is idle while streaming
SENSOR = '"ov7251 3-0060"'
STRIDE, HEIGHT, FRAMES = 832, 480, 60
HERE = os.path.dirname(os.path.abspath(__file__))


def tool(name):
    local = os.path.join(HERE, name)
    return local if os.path.exists(local) else shutil.which(name)


def media(*args):
    subprocess.run([tool("media-ctl"), "-d", "/dev/media0", *args], check=True)


def node(name):
    return subprocess.run([tool("media-ctl"), "-d", "/dev/media0", "-e", name], check=True,
                          capture_output=True, text=True).stdout.strip()


def brightness(raw):
    """Mean 8-bit level of each frame, from the first pixel of every 32-byte block of every 8th line."""
    out = []
    for base in range(0, len(raw) - STRIDE * HEIGHT + 1, STRIDE * HEIGHT):
        values = [int.from_bytes(raw[i:i + 2], "little") & 0x3ff
                  for y in range(0, HEIGHT, 8) for i in range(base + y * STRIDE, base + y * STRIDE + 640 // 25 * 32, 32)]
        out.append(sum(values) / len(values) / 4)
    return out


def sensor_bus():
    adapter = os.path.dirname(os.path.realpath("/sys/bus/i2c/devices/i2c-INT347E:00"))
    return "/dev/" + os.path.basename(adapter)


def read_reg(fd, reg):
    os.write(fd, reg.to_bytes(2, "big"))
    return os.read(fd, 1)[0]


def write_reg(fd, reg, value):
    os.write(fd, reg.to_bytes(2, "big") + bytes([value]))


def phase(label, video, writes, tmp):
    path = os.path.join(tmp, "frames")
    stream = subprocess.Popen([tool("v4l2-ctl"), "-d", video, "--stream-mmap=4", "--stream-count=%d" % FRAMES,
                               "--stream-to=" + path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.6)
    fd = None
    try:
        fd = os.open(sensor_bus(), os.O_RDWR)
        fcntl.ioctl(fd, I2C_SLAVE_FORCE, 0x60)
        for reg, mask, value in writes:
            write_reg(fd, reg, (read_reg(fd, reg) & ~mask) | value)
        regs = "0x3005=%02x 0x3b81=%02x" % (read_reg(fd, 0x3005), read_reg(fd, 0x3b81))
    except OSError as e:
        regs = "i2c: %s" % e
    finally:
        if fd is not None:
            os.close(fd)
    stream.wait(timeout=20)
    with open(path, "rb") as f:
        levels = brightness(f.read())
    os.unlink(path)
    last = levels[-12:]
    print("%-28s %s  mean %.1f  last frames: %s" % (label, regs, sum(last) / len(last), " ".join("%.0f" % v for v in last)))


def main():
    if os.geteuid():
        raise SystemExit("run with sudo")
    subprocess.run(["modprobe", "i2c-dev"], check=True)
    media("-l", SENSOR + ':0 -> "ipu3-csi2 2":0 [1]')
    for pad in (SENSOR + ":0", '"ipu3-csi2 2":0', '"ipu3-csi2 2":1'):
        media("-V", pad + " [fmt:Y10_1X10/640x480]")
    video, subdev = node("ipu3-cio2 2"), node("ov7251 3-0060")
    ctl = tool("v4l2-ctl")
    subprocess.run([ctl, "-d", video, "--set-fmt-video=width=640,height=480,pixelformat=ip3y"], check=True)
    subprocess.run([ctl, "-d", subdev, "--set-ctrl=exposure=504,gain=64"], check=True)
    try:
        with tempfile.TemporaryDirectory(dir="/run") as tmp:
            phase("1 driver defaults", video, [], tmp)
            phase("2 strobe pin on", video, [(0x3005, 0x08, 0x08)], tmp)
            phase("3 strobe pin on, all frames", video, [(0x3005, 0x08, 0x08), (0x3b81, 0xff, 0xff)], tmp)
    finally:
        subprocess.run([ctl, "-d", subdev, "--set-ctrl=exposure=504,gain=16"])
        media("-l", SENSOR + ':0 -> "ipu3-csi2 2":0 [0]')


if __name__ == "__main__":
    main()
