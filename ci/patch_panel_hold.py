#!/usr/bin/env python3
"""The panel goes into edit mode after the same long hold as the desktop (patch_desktop_hold.py, 4 s).

Plasma's panel opens its edit mode when a finger stays on it for Qt's press-and-hold time (0.8 s, a TapHandler in
containments/panel/main.qml). On the tablet a slow tap on a panel icon kept opening it (owner, 2026-12-10). The handler's
own threshold is raised; the right-click menu and the desktop's edit mode still open it at once.

When the file has another layout nothing is changed (Plasma's own behaviour stays) and the build says so.

usage: patch_panel_hold.py <plasma-desktop source tree>
"""
import sys
from pathlib import Path

HOLD_S = 4
QML = "containments/panel/main.qml"
MARK = "// Surface Overdrive:"
ANCHOR = """        acceptedDevices: PointerDevice.TouchScreen | PointerDevice.Stylus
        onLongPressed: Plasmoid.internalAction("configure").trigger()
"""
ADDED = """        acceptedDevices: PointerDevice.TouchScreen | PointerDevice.Stylus
        longPressThreshold: %d %s as long as the desktop's hold (patch_panel_hold.py)
        onLongPressed: Plasmoid.internalAction("configure").trigger()
""" % (HOLD_S, MARK)


def patch(text):
    if MARK in text:
        return text
    if text.count(ANCHOR) != 1:
        return None
    return text.replace(ANCHOR, ADDED)


def main(argv):
    path = Path(argv[1]) / QML
    text = path.read_text()
    patched = patch(text)
    if patched is None:
        print("warning: the layout of %s changed, the panel keeps Qt's press-and-hold time" % path)
        return 0
    if patched != text:
        path.write_text(patched)
        print("patched", path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
