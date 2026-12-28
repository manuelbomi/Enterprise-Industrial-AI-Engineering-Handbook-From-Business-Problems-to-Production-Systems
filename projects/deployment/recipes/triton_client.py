"""Triton Python client recipe. Request construction tested without server.
Actual network invocation is opt-in and restricted to a local synthetic lab.
"""
import argparse
import numpy as np
from projects.deployment.data import validate_matrix
from projects.deployment.runtimes import checked_output

def make_input(raw):
    import tritonclient.http as http
    raw=validate_matrix(raw)
    tensor=http.InferInput("telemetry",list(raw.shape),"FP32")
    tensor.set_data_from_numpy(raw,binary_data=False)
    return tensor

def infer_local(raw):
    import tritonclient.http as http
    with http.InferenceServerClient(url="127.0.0.1:8000",connection_timeout=2,network_timeout=2) as client:
        if not client.is_model_ready("hydraulic_risk","1"):
            raise RuntimeError("approved lab model is not ready")
        result=client.infer("hydraulic_risk",[make_input(raw)],model_version="1",
                           outputs=[http.InferRequestedOutput("failure_probability",binary_data=False)])
        return checked_output(result.as_numpy("failure_probability"),len(raw))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--local-server",action="store_true");a=p.parse_args()
    x=np.array([[135,60,5,.55]],np.float32)
    if a.local_server:print(infer_local(x))
    else:
        t=make_input(x);print(t.name(),t.shape(),t.datatype())
