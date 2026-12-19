# Recognizer accuracy on LFW

How often each recognizer accepts a stranger or refuses the right person. Photos: `lfw.tgz` (files/5976018) and `pairs.txt` (files/5976006) from
ndownloader.figshare.com, the mirror scikit-learn uses; ask the owner before downloading, never commit them.

Build `Containerfile` (on top of `localhost/ov-bench`, see `../Containerfile`) as `localhost/ov-acc`, then run with `--network none` and these mounts:
this folder `/s`, a work folder `/w`, the photos `/lfw` (unpacked in `/lfw/x/lfw`), the models `/models`, the opset-13 models of `../quantize.py` `/out`.

1. `prep.py`: detect and align every face as Gaze does (bilinear sampling instead of its nearest pixel).
2. `quant.py <model> <real|pct|rr>`: 8-bit models calibrated on faces of people who are not in the pairs.
3. `embed.py <model> <tag> <320|224> <threads>`: one at a time; several together starve each other.
4. `evaluate.py`: the table, over all 87 million different-person and 242 thousand same-person pairs.
