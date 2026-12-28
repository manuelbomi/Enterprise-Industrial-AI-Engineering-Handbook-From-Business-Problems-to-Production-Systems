"""Train the same small synthetic CPU model for portable runtimes.

No downloads, serialized pickles, or committed weights. Independent synthetic
asset partitions: fit on train; threshold on validation; quantization scales
on calibration only; evaluate on test. This is a deployment study, not an
industrial failure prediction qualification.
"""
from __future__ import annotations

from pathlib import Path
import json
import numpy as np

from projects.deployment.data import make_split, choose_threshold, metric_report, FEATURES


def train():
    import torch
    from torch import nn
    from sklearn.linear_model import LogisticRegression

    torch.manual_seed(712)
    torch.set_num_threads(2)
    x,y,_=make_split("train")
    vx,vy,_=make_split("validation")
    mean=x.mean(0,dtype=np.float64).astype(np.float32)
    scale=x.std(0,dtype=np.float64).astype(np.float32)
    if np.any(scale<=0): raise ValueError("degenerate fit feature")
    class Model(nn.Module):
        def __init__(self):
            super().__init__()
            # Preprocessing is part of the graph, not a separately remembered
            # service-side transformation. Raw contract order is fixed.
            self.register_buffer("mean",torch.from_numpy(mean))
            self.register_buffer("scale",torch.from_numpy(scale))
            self.layers=nn.Sequential(nn.Linear(4,64),nn.ReLU(),nn.Linear(64,32),nn.ReLU(),nn.Linear(32,1))
        def logits(self, raw):
            return self.layers((raw-self.mean)/self.scale)
        def forward(self,raw):
            return torch.sigmoid(self.logits(raw))
    model=Model()
    opt=torch.optim.Adam(model.parameters(),lr=.008,weight_decay=.0005)
    xx=torch.from_numpy(x); yy=torch.from_numpy(y.astype(np.float32)).reshape(-1,1)
    for _ in range(150):
        opt.zero_grad(set_to_none=True)
        loss=nn.functional.binary_cross_entropy_with_logits(model.logits(xx),yy)
        loss.backward()
        opt.step()
    model.eval()
    with torch.inference_mode():
        validation=model(torch.from_numpy(vx)).numpy().ravel()
    threshold=choose_threshold(vy,validation)
    baseline=LogisticRegression(max_iter=200,random_state=712).fit((x-mean)/scale,y)
    baseline_threshold=choose_threshold(vy,baseline.predict_proba((vx-mean)/scale)[:,1])
    return model,threshold,baseline,baseline_threshold


def predict(model,x):
    import torch
    with torch.inference_mode():
        return model(torch.from_numpy(np.ascontiguousarray(x))).cpu().numpy().reshape(-1)


def export(model,path:Path):
    """Actual Torch ONNX exporter, variable batch but static four feature columns."""
    import torch
    import onnx
    model.eval()
    example=torch.zeros((2,4),dtype=torch.float32)
    torch.onnx.export(model,example,str(path),input_names=["telemetry"],
                       output_names=["failure_probability"],opset_version=17,
                       dynamic_axes={"telemetry":{0:"batch"},"failure_probability":{0:"batch"}},
                       dynamo=False)
    graph=onnx.load(str(path),load_external_data=False)
    onnx.checker.check_model(graph)
    return {"opset":graph.opset_import[0].version,"nodes":len(graph.graph.node),
            "features":list(FEATURES),"bytes":path.stat().st_size}


def run():
    from tempfile import TemporaryDirectory
    x,y,_=make_split("test")
    m,t,b,bt=train()
    probs=predict(m,x)
    baseline=b.predict_proba((x-m.mean.numpy())/m.scale.numpy())[:,1]
    with TemporaryDirectory(prefix="handbook-export-") as tmp:
        meta=export(m,Path(tmp)/"model.onnx")
    return {"model":metric_report(y,probs,t),"logistic_baseline":metric_report(y,baseline,bt),
            "export":meta,"fit_seed":712,"split":"distinct synthetic asset observations"}


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
