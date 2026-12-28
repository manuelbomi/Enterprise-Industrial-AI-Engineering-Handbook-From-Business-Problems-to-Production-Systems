"""Measure synchronized matrix inference on CPU or explicitly requested CUDA.

No cloud provisioning, GPU driver installation or silent CPU fallback.
"""
import argparse
import json
import time
import numpy as np


def run(device="cpu",width=256,batch=32,repeats=100):
    import torch
    if device not in ("cpu","cuda") or not 1<=width<=2048 or not 1<=batch<=256:
        raise ValueError("unsupported device or dimensions")
    if device=="cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but unavailable; no GPU result")
    torch.manual_seed(41);torch.set_num_threads(2)
    host=torch.randn(batch,width);weight=torch.randn(width,width).to(device)
    resident=host.to(device)
    def sync():
        if device=="cuda":torch.cuda.synchronize()
    with torch.inference_mode():
        for _ in range(20):resident@weight
        sync()
        timings={"resident":[],"host_to_device_and_back":[]}
        for _ in range(repeats):
            sync();t=time.perf_counter_ns();out=resident@weight;sync()
            timings["resident"].append((time.perf_counter_ns()-t)/1e6)
            sync();t=time.perf_counter_ns();out=(host.to(device)@weight).cpu();sync()
            timings["host_to_device_and_back"].append((time.perf_counter_ns()-t)/1e6)
    return {"device":device,"hardware":torch.cuda.get_device_name() if device=="cuda" else "local CPU",
            "torch":torch.__version__,"batch":batch,"width":width,"dtype":"float32",
            "minimum_tensor_bytes":4*(width*width+2*batch*width),
            "repeats":repeats,"timings":{k:{"p50_ms":float(np.percentile(v,50)),
                                           "p95_ms":float(np.percentile(v,95))} for k,v in timings.items()}}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--device",choices=["cpu","cuda"],default="cpu")
    p.add_argument("--width",type=int,default=256);p.add_argument("--batch",type=int,default=32)
    a=p.parse_args();print(json.dumps(run(a.device,a.width,a.batch),indent=2))
