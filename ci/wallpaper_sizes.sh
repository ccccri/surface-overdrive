#!/usr/bin/env bash
# Screen-sized copies of the default wallpaper, for each orientation of the Surface Go screen.
#
# Fedora's wallpaper is one 4096x4096 JPEG XL image. Plasma loads it again at every turn of the screen, and on the Surface Go's
# processor decoding it takes about a second, during which the desktop and the panel keep their old size. Measured: with a
# JPEG at the size of the screen, the desktop has its new size 70-190 ms after a turn instead of up to 1.5 s. Plasma picks the
# file whose name matches the screen size, so the copies only need to sit next to the original.
#
# The lock screen does not always ask for the screen size: after a turn back to landscape it asked for another size (measured
# 2026-12-18: it opened the 4096x4096 night picture and spent 5.3 s decoding it, the pad and the clock frozen at the portrait size).
# So "link" (run in the final image) replaces every other size of the package with a link to the copy of the same orientation:
# whatever size Plasma picks, it loads a screen-sized JPEG (turn back to landscape: 0.1 s).
#
# usage: wallpaper_sizes.sh <output root>      (run in a stage built from the base image)
#        wallpaper_sizes.sh link [<root>]      (run in the final image, after the copies are in place)
set -euo pipefail
if [ "${1:-}" = link ]; then
    root=${2:-}
    pkg=$(readlink -f "$root/usr/share/wallpapers/Default")
    for dir in images images_dark; do
        d="$pkg/contents/$dir"
        [ -f "$d/1800x1200.jpg" ] && [ -f "$d/1200x1800.jpg" ] || { echo "skipped: no screen-sized copies in $d"; continue; }
        for f in "$d"/*.jxl; do
            [ -e "$f" ] || [ -L "$f" ] || continue
            n=$(basename "$f" .jxl); w=${n%x*}; h=${n#*x}
            case "$w$h" in *[!0-9]*|"") echo "skipped: $f is not named WIDTHxHEIGHT"; continue;; esac
            if [ "$h" -gt "$w" ]; then t=1200x1800.jpg; else t=1800x1200.jpg; fi
            rm -f "$f"
            [ "$n.jpg" = "$t" ] || ln -sfn "$t" "$d/$n.jpg"
        done
        echo "linked: every size in $d to the screen-sized copies"
    done
    exit 0
fi
out=${1:?usage: wallpaper_sizes.sh <output root>}
pkg=$(readlink -f /usr/share/wallpapers/Default)
for dir in images images_dark; do
    [ -d "$pkg/contents/$dir" ] || continue
    src=$(find "$pkg/contents/$dir" -maxdepth 1 -name '*.jxl' -print -quit)
    [ -n "$src" ] || { echo "no JPEG XL image in $pkg/contents/$dir: nothing to do"; continue; }
    src=$(readlink -f "$src")
    mkdir -p "$out$pkg/contents/$dir"
    djxl "$src" /tmp/wallpaper.png >/dev/null
    for size in 1800x1200 1200x1800; do
        vipsthumbnail /tmp/wallpaper.png --size "$size" --smartcrop centre -o "$out$pkg/contents/$dir/$size.jpg[Q=92,strip]"
    done
    ls -la "$out$pkg/contents/$dir"
done
