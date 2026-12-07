#!/usr/bin/env python3
"""Fit Gaze to the Surface Go. Unlike the Plasma patchers this one stops the build when its anchors are gone (D-029).

  patch_gaze.py source <tree>        gazed refuses processors without AVX2 because the ONNX Runtime it ships needs it. The
                                     Pentium 4415Y has none: let it run when another runtime is named (GAZE_CPU_ORT_PATH,
                                     Fedora's picks its code by processor).
  patch_gaze.py config <config.toml> infrared camera only, fed by the bridge (ir/); eyes open and on the camera to unlock.
"""
import sys
from pathlib import Path

AVX = 'std::arch::is_x86_feature_detected!("avx2")'
AVX_PATCHED = AVX + ' || std::env::var_os("GAZE_CPU_ORT_PATH").is_some()'
CAMERAS = '''# Surface Overdrive: the infrared camera alone, through overdrive-irbridge (it drives the LED itself)
rgb = ""
ir = "/dev/video42"
ir_source_marker = "/run/surface_ir_bridge_dev"
ir_source_driver = "ipu3-cio2"
emitter_enabled = false
'''
CONFIG = (('rgb = "primary"\n', CAMERAS),
          ("require_attention = false\n", "require_attention = true\n"))


def patch_source(text):
    if AVX_PATCHED in text:
        return text
    if text.count(AVX) != 1:
        raise ValueError("the AVX2 check of gazed is not where it was")
    return text.replace(AVX, AVX_PATCHED)


def patch_config(text):
    if CAMERAS in text:
        return text
    lines = text.splitlines(keepends=True)
    for old, new in CONFIG:
        if lines.count(old) != 1:
            raise ValueError("config.toml has no single line %r" % old.strip())
        lines[lines.index(old)] = new
    return "".join(lines)


def main(argv):
    if len(argv) != 2 or argv[0] not in ("source", "config"):
        print(__doc__, file=sys.stderr)
        return 2
    path = Path(argv[1])
    if argv[0] == "source":
        path = path / "crates/gaze-core/src/cpu.rs"
    patch = patch_source if argv[0] == "source" else patch_config
    try:
        path.write_text(patch(path.read_text()))
    except (OSError, ValueError) as e:
        print("error: %s: %s" % (path, e), file=sys.stderr)
        return 1
    print("patched: %s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
