#!/usr/bin/env python3
"""Fit Gaze to the Surface Go. Unlike the Plasma patchers this one stops the build when its anchor is gone (D-029).

  patch_gaze.py source <tree>   Gaze refuses processors without AVX2 because the ONNX Runtime it ships needs it. The Pentium
                                4415Y has none: let it run when another runtime is named (GAZE_CPU_ORT_PATH, Fedora's picks its
                                code by processor). The command line and `gaze doctor` have no such variable: for them the
                                drop-in of gazed's unit that sets it counts too.

The settings (cameras, security) are not patched here: src/overdrive/face.py writes them, at build time and on the tablet.
"""
import sys
from pathlib import Path

AVX = 'std::arch::is_x86_feature_detected!("avx2")'
DROPIN = "/usr/lib/systemd/system/gazed.service.d/50-surface-overdrive.conf"
AVX_PATCHED = (AVX + ' || std::env::var_os("GAZE_CPU_ORT_PATH").is_some()'
               ' || std::path::Path::new("%s").exists()' % DROPIN)


def patch_source(text):
    if AVX_PATCHED in text:
        return text
    if text.count(AVX) != 1:
        raise ValueError("the AVX2 check of gazed is not where it was")
    return text.replace(AVX, AVX_PATCHED)


def main(argv):
    if len(argv) != 2 or argv[0] != "source":
        print(__doc__, file=sys.stderr)
        return 2
    path = Path(argv[1]) / "crates/gaze-core/src/cpu.rs"
    try:
        path.write_text(patch_source(path.read_text()))
    except (OSError, ValueError) as e:
        print("error: %s: %s" % (path, e), file=sys.stderr)
        return 1
    print("patched: %s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
