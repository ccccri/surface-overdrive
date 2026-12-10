#!/usr/bin/env python3
"""Defaults of Plasma that the owner chose, made in the image build.

  panel   The panel of a new desktop: at the bottom, centred, out of the way of windows (dodge windows), translucent and
          floating, with a launcher tall enough not to scroll its categories, and without the virtual desktop pager (with a fullscreen app on a desktop of its own it showed two
          boxes next to the launcher, and a touch on the wrong one moved the app's window to desktop 1). Appended to Plasma's default panel template, which every global theme loads, so it also applies when the
          desktop layout is reset from the global theme.
  noface  No user picture on the lock screen, the login screen and the shutdown screen: the name stays, in the same place. The
          picture is drawn by UserDelegate.qml of the module org.kde.breeze.components, which all three use. The module is
          compiled into its plugin and its qmldir says to prefer the compiled files, so the edited file on disk counts only
          once that "prefer" line is gone (the other files of the module on disk are the same as the compiled ones).
          The picture can still be chosen in System Settings, and the launcher (Kickoff, compiled) still shows it.
  clock   The big clock of the lock screen, the login screen and the shutdown screen (Clock.qml of the same module) shows
          24-hour time, "13:45", whatever the region's format (the owner's choice: with English as the language it showed
          "1:45 PM"). The date under it stays as the region writes it, in full. Needs "noface" (the qmldir without "prefer").
  wallpaper  The wallpaper pages (System Settings > Wallpaper, and the desktop's "Configure Desktop and Wallpaper") hold the
          grid of pictures, which scrolls, inside a page that is a scrolling area too. That outer area has nothing to
          scroll, but a finger still dragged it up and down (overshoot and bounce), and a drag that began as the page's did
          not move the pictures. From the grid (ThumbnailsComponent.qml of the image wallpaper, a file on disk) every
          scrolling area around it is told to stop at its ends and to take drags only when it has something to scroll.

When a file has a layout this was not written for, it is left as it is and the build goes on with a warning.

usage: patch_plasma_defaults.py panel|noface|clock|wallpaper [path]
"""
import sys
from pathlib import Path

MARK = "// Surface Overdrive:"

PANEL_DEFAULT = "/usr/share/plasma/layout-templates/org.kde.plasma.desktop.defaultPanel/contents/layout.js"
PANEL_ANCHOR = 'panel.addWidget("org.kde.plasma.kickoff")'
PANEL_LINES = """%s the owner's panel: at the bottom, centred, out of the way of windows, translucent, floating
panel.location = "bottom"
panel.alignment = "center"
panel.hiding = "dodgewindows"
panel.opacity = "translucent"
panel.floating = true

""" % MARK

# Kickoff's own height (509) left its category list a few pixels too short on the tablet: a scroll bar with nothing to scroll
# (owner, 2026-12-10). 528 measured on the tablet's screen; currentConfigGroup [] is the widget's top group, where Kickoff keeps it.
KICKOFF_HEIGHT = 528
KICKOFF_LINES = """
%s the launcher tall enough that its category list does not scroll
kickoff.currentConfigGroup = []
kickoff.writeConfig("popupHeight", %d)""" % (MARK, KICKOFF_HEIGHT)

WALLPAPER_GRID = "/usr/share/plasma/wallpapers/org.kde.image/contents/ui/ThumbnailsComponent.qml"
WALLPAPER_ANCHOR = "    KCM.SettingHighlighter {\n        target: wallpapersGrid\n"
WALLPAPER_LINES = """    %s only the grid of pictures scrolls; the page around it moves only when it has something to scroll
    Timer {
        interval: 0; running: true
        onTriggered: {
            for (let p = thumbnailsComponent.parent, depth = 0; p && depth < 40; p = p.parent, depth++) {
                if (p.contentY === undefined || p.contentHeight === undefined || p.boundsBehavior === undefined) continue
                const area = p
                area.boundsBehavior = Flickable.StopAtBounds
                area.interactive = Qt.binding(() => area.contentHeight > area.height + 1)
            }
        }
    }

""" % MARK

FACE_DIR = "/usr/lib64/qt6/qml/org/kde/breeze/components"
FACE_CHANGES = [
    # the translucent circle under the picture
    ("""        color: Kirigami.Theme.backgroundColor
        opacity: 0.6
    }
""",
     """        color: Kirigami.Theme.backgroundColor
        opacity: 0.6
        %s no user picture anywhere (the name stays where it was)
        visible: false
    }
""" % MARK),
    # the picture (or icon) itself: it keeps its size, so that the name does not move
    ("""        id: imageSource
""",
     """        id: imageSource
        visible: false
"""),
    # the rounded copy of the picture that is actually drawn
    ("""    ShaderEffect {
""",
     """    ShaderEffect {
        visible: false
"""),
]


PAGER = 'panel.addWidget("org.kde.plasma.pager")\n'
NO_PAGER = '%s no pager (see patch_plasma_defaults.py)\n//panel.addWidget("org.kde.plasma.pager")\n' % MARK


def patch_panel(text):
    if MARK in text:
        return text
    if text.count(PANEL_ANCHOR) != 1:
        return None
    text = text.replace(PANEL_ANCHOR, PANEL_LINES + "var kickoff = " + PANEL_ANCHOR + KICKOFF_LINES)
    if text.count(PAGER) == 1:
        text = text.replace(PAGER, NO_PAGER)
    return text


def patch_face(text):
    if MARK in text:
        return text
    for old, new in FACE_CHANGES:
        if text.count(old) != 1:
            return None
        text = text.replace(old, new)
    return text


CLOCK_OLD = "text: Qt.formatTime(timeSource.dateTime, Qt.locale(), Locale.ShortFormat)"
CLOCK_NEW = 'text: Qt.formatTime(timeSource.dateTime, "HH:mm") %s 24-hour time whatever the region' % MARK


def patch_clock(text):
    if MARK in text:
        return text
    if text.count(CLOCK_OLD) != 1:
        return None
    return text.replace(CLOCK_OLD, CLOCK_NEW)


def patch_wallpaper(text):
    if MARK in text:
        return text
    if text.count(WALLPAPER_ANCHOR) != 1:
        return None
    return text.replace(WALLPAPER_ANCHOR, WALLPAPER_LINES + WALLPAPER_ANCHOR)


def patch_qmldir(text):
    """Without the "prefer" line the files on disk are used (None when there is no such line to drop)."""
    lines = text.splitlines(keepends=True)
    kept = [line for line in lines if not line.startswith("prefer ")]
    if len(kept) == len(lines):
        return None
    return "".join(kept)


def write(path, original, patched, what):
    if patched is None:
        print("WARNING: the layout of %s changed, %s is left as Plasma has it" % (path, what))
        return False
    if patched != original:
        path.write_text(patched)
        print("patched", path)
    else:
        print("already patched", path)
    return True


def main(argv):
    if len(argv) < 2 or argv[1] not in ("panel", "noface", "clock", "wallpaper"):
        print(__doc__)
        return 2
    if argv[1] == "panel":
        path = Path(argv[2] if len(argv) > 2 else PANEL_DEFAULT)
        text = path.read_text()
        write(path, text, patch_panel(text), "the default panel")
        return 0
    if argv[1] == "wallpaper":
        path = Path(argv[2] if len(argv) > 2 else WALLPAPER_GRID)
        text = path.read_text()
        write(path, text, patch_wallpaper(text), "the wallpaper page's scrolling")
        return 0
    folder = Path(argv[2] if len(argv) > 2 else FACE_DIR)
    if argv[1] == "clock":
        path = folder / "Clock.qml"
        text = path.read_text()
        write(path, text, patch_clock(text), "the lock screen's clock")
        return 0
    delegate, qmldir = folder / "UserDelegate.qml", folder / "qmldir"
    text = delegate.read_text()
    patched = patch_face(text)
    if patched is None:
        print("WARNING: the layout of %s changed, the user picture stays" % delegate)
        return 0
    qtext = qmldir.read_text()
    qpatched = qtext if MARK in text else patch_qmldir(qtext)
    if qpatched is None and "prefer " in qtext:
        print("WARNING: cannot read %s, the user picture stays" % qmldir)
        return 0
    write(delegate, text, patched, "the user picture")
    if qpatched is not None and qpatched != qtext:
        qmldir.write_text(qpatched)
        print("patched", qmldir)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
