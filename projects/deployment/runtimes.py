"""Same held-out rows, same model, same preprocessing: compare CPU runtimes.

Timing is deliberately local and synchronous: no network, queues, or training.
A result is evidence about this experiment, not about another machine.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import json
import numpy as np
from projects.deployment.data import make_split, validate_matrix, metric_report
from projects.deployment.model import train, export, predict


class Ort:
    def __init__(self, artifact):
        import onnxruntime as ort
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(artifact, sess_options=options,
                                            providers=["CPUExecutionProvider"])
        if self.session.get_providers()[0] != "CPUExecutionProvider":
            raise RuntimeError("unexpected inference provider")
    def __call__(self, x):
        raw = validate_matrix(x)
        return checked_output(self.session.run(["failure_probability"], {"telemetry": raw})[0],len(raw))


class OpenVino:
    def __init__(self, path, hint="LATENCY"):
        import openvino as ov
        self.model = ov.Core().compile_model(str(path), "CPU", {
            "PERFORMANCE_HINT": hint, "INFERENCE_PRECISION_HINT": "f32",
            "INFERENCE_NUM_THREADS": 2})
    def __call__(self, x):
        raw = validate_matrix(x)
        return checked_output(self.model({"telemetry":raw})[self.model.output("failure_probability")],len(raw))


def checked_output(out,n):
    """Do not silently accept a wrong output shape, NaN or invalid probability."""
    out = np.asarray(out)
    if out.shape != (n,1) or not np.isfinite(out).all() or np.any((out<0)|(out>1)):
        raise ValueError("invalid inference output")
    return out.ravel().copy()


def predict_batches(fn,x,batch=32):
    return np.concatenate([fn(x[i:i+batch]) for i in range(0,len(x),batch)])


def benchmark(fn,x,repeat=100,warmup=15):
    """Include validation, dispatch, and result copy; not just kernel time."""
    for _ in range(warmup): fn(x)
    ns=[]
    for _ in range(repeat):
        start=perf_counter_ns();fn(x);ns.append(perf_counter_ns()-start)
    ms=np.array(ns)/1e6
    return {"batch":len(x),"calls":repeat,"warmup":warmup,
            "p50_ms":float(np.percentile(ms,50)),
            "p95_ms":float(np.percentile(ms,95)),
            "p99_ms":float(np.percentile(ms,99)),
            "rows_per_second":float(len(x)*repeat/(sum(ns)/1e9))}


def compare(fn,ref,x,y,threshold):
    p=predict_batches(fn,x)
    return {"max_absolute_error":float(np.max(np.abs(p-ref))),
            "mean_absolute_error":float(np.mean(np.abs(p-ref))),
            "decision_flips":int(np.sum((p>=threshold)!=(ref>=threshold))),
            "metrics":metric_report(y,p,threshold),
            "latency":[benchmark(fn,x[:b]) for b in (1,8,32,64)]}


def quantize(src,dynamic,static):
    from onnxruntime.quantization import (quantize_dynamic, quantize_static,
        QuantType, QuantFormat, CalibrationDataReader)
    from onnxruntime.quantization.shape_inference import quant_pre_process
    preprocessed=src.with_name("prepared.onnx")
    quant_pre_process(str(src),str(preprocessed))
    # Weights-only quantization obtains dynamic activation ranges during inference.
    quantize_dynamic(str(preprocessed),str(dynamic),weight_type=QuantType.QInt8)
    class Reader(CalibrationDataReader):
        def __init__(self):
            x,_,_=make_split("calibration")
            self.batches=iter({"telemetry":x[i:i+32]} for i in range(0,len(x),32))
        def get_next(self): return next(self.batches,None)
    # QDQ marks quantize/dequantize boundaries; the kernel provider decides fusion.
    quantize_static(str(preprocessed),str(static),Reader(),quant_format=QuantFormat.QDQ,
                    activation_type=QuantType.QInt8,weight_type=QuantType.QInt8)


def run():
    import platform, importlib.metadata as md
    x,y,_=make_split("test")
    model,t,baseline,bt=train()
    ref=predict(model,x)
    with TemporaryDirectory(prefix="handbook-runtime-") as directory:
        root=Path(directory); src=root/"model.onnx"; dynamic=root/"dynamic.onnx"; static=root/"static.onnx"
        meta=export(model,src);quantize(src,dynamic,static)
        results={}
        for name,make,path in (
            ("onnx_fp32",lambda:Ort(str(src)),src),
            ("openvino_fp32",lambda:OpenVino(src),src),
            ("ort_dynamic_int8",lambda:Ort(str(dynamic)),dynamic),
            ("ort_static_qdq",lambda:Ort(str(static)),static)):
            start=perf_counter_ns();fn=make();init_ms=(perf_counter_ns()-start)/1e6
            # Session creation is separate from warm request latency.
            results[name]={"artifact_bytes":path.stat().st_size,"init_ms":init_ms,
                           **compare(fn,ref,x,y,t)}
    bp=baseline.predict_proba((x-model.mean.numpy())/model.scale.numpy())[:,1]
    return {"environment":{"platform":platform.platform(),"threads":2,
             **{p:md.version(p) for p in ("torch","onnx","onnxruntime","openvino","numpy")}},
            "export":meta,"reference":metric_report(y,ref,t),
            "logistic_baseline":metric_report(y,bp,bt),"runtimes":results}


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
