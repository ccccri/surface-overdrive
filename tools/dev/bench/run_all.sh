#!/bin/bash
# Surface Overdrive model bench: ORT (gazed bench mode) then OpenVINO, in the sandbox, no network, models read-only.
cd /var/tmp/ovbench
echo "start $(date) battery $(cat /sys/class/power_supply/BAT1/capacity) ac $(cat /sys/class/power_supply/ADP1/online 2>/dev/null)"
for rep in 1 2 3; do for thr in 1 2 4; do
  echo "== ORT rep $rep threads $thr"
  podman run --rm --network none -v $PWD/m:/m:ro,Z -v $PWD/ort:/ort:ro,Z -e GAZE_SURFACE_BENCH=/m -e GAZE_SURFACE_THREADS=$thr -e GAZE_CPU_ORT_PATH=/ort/libonnxruntime.so localhost/ov-bench:latest timeout 900 gazed-bench 2>&1 | grep -v "^$"
done; done
echo "== OV"
podman run --rm --network none -v $PWD/m:/m:ro,Z localhost/ov-bench:py python3 /m/ov_stats.py /m 60 2>&1
echo "end $(date) temp $(cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null | tr "\n" " ")"
