import onnx, onnx.reference  # before onnxruntime: Fedora's onnxruntime registers schemas that break onnx.reference
import sys, numpy as np
from onnxruntime.quantization import quantize_dynamic, quantize_static, QuantType, CalibrationDataReader, QuantFormat
d = sys.argv[1]
for name in ["w600k_r50", "w600k_mbf"]:
    from onnxruntime.quantization.shape_inference import quant_pre_process
    raw = f"{d}/models/{name}.onnx"
    src = f"{d}/out/{name}_pre.onnx"
    from onnx import version_converter
    m = onnx.load(raw)
    print(name, "opset", m.opset_import[0].version)
    if m.opset_import[0].version < 13:
        m = version_converter.convert_version(m, 13)
    onnx.save(m, f"{d}/out/{name}_op13.onnx")
    quant_pre_process(f"{d}/out/{name}_op13.onnx", src, skip_optimization=True, skip_symbolic_shape=True)
    class R(CalibrationDataReader):
        def __init__(s):
            rng = np.random.default_rng(0)
            s.it = iter([{"input.1": rng.uniform(-1, 1, (1, 3, 112, 112)).astype(np.float32)} for _ in range(16)])
        def get_next(s): return next(s.it, None)
    import onnx
    inp = onnx.load(src).graph.input[0].name
    class R2(R):
        def __init__(s):
            rng = np.random.default_rng(0)
            s.it = iter([{inp: rng.uniform(-1, 1, (1, 3, 112, 112)).astype(np.float32)} for _ in range(16)])
    quantize_static(src, f"{d}/out/{name}_qdq8.onnx", R2(), quant_format=QuantFormat.QDQ, per_channel=False)
    quantize_static(src, f"{d}/out/{name}_qop8.onnx", R2(), quant_format=QuantFormat.QOperator, per_channel=False)
    print("done", name)
