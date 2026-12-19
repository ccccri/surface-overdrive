# Gaze's settings page without a camera

Runs the real `kcm_gaze.so` in a container against `fake.py`, a stand-in for gazed on a private bus that plays one enrollment
(2 s of picture, the hand-over to the infrared camera, the pose taken, the picture again, done), and photographs each stage.

    podman build -t gazepage tools/dev/gazepage
    # a work folder with fake.py, run.sh and face.jpg (any 4:3 picture, never a real person's), and one with kcm_gaze.so
    podman run --rm --network none -v WORK:/w:z -v KCM:/k:ro,z gazepage bash /w/run.sh 1188 102 903 466

The four numbers are where "Improve" and "Start Capture" are clicked (window 1240x830). Pictures: `a` before, `b` capturing, `c` captured,
`d` picture again, `e` done (failed with `-e FAIL=1`). Build the page from Gaze's own files: `ci/patch_gaze.py` refuses a tree patched by another version of itself.
