import onnx, onnx.reference
import sys, json, numpy as np
from onnxruntime.quantization import quantize_static, CalibrationDataReader, QuantFormat, CalibrationMethod
name,var=sys.argv[1:]
files=json.load(open("/w/files.json")); used={l.split("\t")[i] for l in open("/lfw/pairs.txt").read().splitlines()[1:] for i in ((0,) if len(l.split("\t"))==3 else (0,2))}
idx=[i for i,f in enumerate(files) if f.split("/")[0] not in used]
idx=np.random.default_rng(1).permutation(idx)[:24 if var=="pct" else 200]
print(name,var,"calibration pictures",len(idx),"people in the pairs are excluded",flush=True)
c=np.load("/w/crops320.npy",mmap_mode="r"); import shutil; src=shutil.copy(f"/out/{name}_pre.onnx","/tmp/src.onnx"); inp=onnx.load(src).graph.input[0].name
class R(CalibrationDataReader):
    def __init__(s): s.it=iter(idx)
    def get_next(s):
        i=next(s.it,None); return None if i is None else {inp:((c[i].astype(np.float32)-127.5)/127.5).transpose(2,0,1)[None]}
kw=dict(quant_format=QuantFormat.QDQ,per_channel=False)
if var=="pct": kw.update(calibrate_method=CalibrationMethod.Percentile,extra_options={"CalibPercentile":99.99})
if var=="rr": kw.update(reduce_range=True)
quantize_static(src,f"/w/{name}_{var}.onnx",R(),**kw); print("done",name,var)
