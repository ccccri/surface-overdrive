#!/usr/bin/env python3
"""The administrator prompt fits its content again when a message appears or goes.

polkit-kde-agent's dialog (qml/QuickAuthDialog.qml) has a fixed size: minimum = maximum = its content's height, updated when
the content changes. It sets the minimum first, then the maximum. When the content grows (Gaze's blue message appears), the
new minimum is above the old maximum: the window stays as it was and Details, OK and Cancel fall out of it (owner,
2026-12-10). Here the order follows the direction: growing, maximum first; shrinking, minimum first. Closing the message
then shrinks the window back (owner, 2026-12-11).

When the file has another layout nothing is changed (Plasma's own dialog stays) and the build says so.

usage: patch_polkit_fit.py <polkit-kde-agent-1 source tree>
"""
import sys
from pathlib import Path

QML = "qml/QuickAuthDialog.qml"
MARK = "// Surface Overdrive:"
ANCHOR = """    onIntendedWindowHeightChanged: {
        minimumHeight = intendedWindowHeight;
        height = intendedWindowHeight;
        maximumHeight = intendedWindowHeight
    }
"""
ADDED = """    onIntendedWindowHeightChanged: {
        %s growing, the maximum first, or the new minimum is above the old maximum and nothing moves (patch_polkit_fit.py)
        if (intendedWindowHeight > maximumHeight) {
            maximumHeight = intendedWindowHeight;
            minimumHeight = intendedWindowHeight;
        } else {
            minimumHeight = intendedWindowHeight;
            maximumHeight = intendedWindowHeight;
        }
        height = intendedWindowHeight;
    }
""" % MARK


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
        print("warning: the layout of %s changed, the administrator prompt keeps its own sizing" % path)
        return 0
    if patched != text:
        path.write_text(patched)
        print("patched", path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
