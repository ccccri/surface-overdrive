# Time each ONNX model with OpenVINO directly (no ONNX Runtime): median of 15 runs after 3 warm-ups.
import sys, os, time, numpy as np, openvino as ov
d = sys.argv[1]
core = ov.Core()
print("devices", core.available_devices)
sizes = {"det_500m": 320, "w600k": 112, "eye": 32, "flir": 128}
for name in sorted(os.listdir(d)):
    if not name.endswith(".onnx"): continue
    size = next((v for k, v in sizes.items() if k in name), None)
    if size is None: continue
    for device in ["CPU"] + [x for x in core.available_devices if x.startswith("GPU")]:
        for hint in ["LATENCY"]:
            try:
                t = time.time()
                m = core.read_model(f"{d}/{name}")
                m.reshape({m.inputs[0].any_name: [1, 3, size, size]})
                c = core.compile_model(m, device, {"PERFORMANCE_HINT": hint})
                load = (time.time() - t) * 1000
                r = c.create_infer_request()
                x = np.zeros((1, 3, size, size), np.float32)
                ts = []
                for i in range(18):
                    t = time.time(); r.infer({0: x}); 
                    if i >= 3: ts.append((time.time() - t) * 1000)
                ts.sort()
                print(f"{name} {device} {size}: load {load:.0f} ms, median {ts[len(ts)//2]:.1f} ms, min {ts[0]:.1f} ms")
            except Exception as e:
                print(f"{name} {device}: {str(e)[:150]}")
