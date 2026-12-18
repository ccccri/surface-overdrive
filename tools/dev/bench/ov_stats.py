# Time every ONNX model in a folder with OpenVINO (CPU), for 1, 2 and 4 threads: median, p90, min, stdev of N runs after warm-up.
import sys, os, time, statistics, numpy as np, openvino as ov
d, runs = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 60
core = ov.Core()
sizes = {"w600k": [112], "eye": [32], "flir": [128], "det_500m": [160, 224, 256, 320, 480, 640]}
for name in sorted(os.listdir(d)):
    if not name.endswith(".onnx"): continue
    sz = next((v for k, v in sizes.items() if k in name), None)
    if sz is None: continue
    for size in sz:
        for thr in (1, 2, 4):
            try:
                m = core.read_model(f"{d}/{name}")
                m.reshape({m.inputs[0].any_name: [1, 3, size, size]})
                t = time.time()
                c = core.compile_model(m, "CPU", {"PERFORMANCE_HINT": "LATENCY", "INFERENCE_NUM_THREADS": thr})
                load = (time.time() - t) * 1000
                r = c.create_infer_request()
                x = np.random.default_rng(0).standard_normal((1, 3, size, size)).astype(np.float32)
                n = runs if "r50" not in name else max(20, runs // 3)
                for _ in range(5): r.infer({0: x})
                ts = []
                for _ in range(n):
                    t = time.perf_counter(); r.infer({0: x}); ts.append((time.perf_counter() - t) * 1000)
                ts.sort()
                print(f"OV {name} {size} thr{thr} n{n}: median {statistics.median(ts):.1f} p90 {ts[int(n*0.9)-1]:.1f} min {ts[0]:.1f} sd {statistics.pstdev(ts):.1f} load {load:.0f}", flush=True)
            except Exception as e:
                print(f"OV {name} {size} thr{thr}: ERROR {str(e)[:120]}", flush=True)
