"""Execute real LiteRT CPU models; compare same Torch reference and test split."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
from projects.deployment.data import make_split,validate_matrix
from projects.deployment.model import train,predict
from projects.deployment.runtimes import compare,checked_output


class Lite:
    def __init__(self,path,normalization=None):
        from ai_edge_litert.interpreter import Interpreter
        self.interpreter=Interpreter(model_path=str(path),num_threads=2)
        self.batch=None
        self.normalization=normalization
    def __call__(self,x):
        x=validate_matrix(x)
        if self.normalization is not None:
            mean,scale=self.normalization
            x=(x-mean)/scale
        if self.batch!=len(x):
            inp=self.interpreter.get_input_details()[0]
            self.interpreter.resize_tensor_input(inp["index"],[len(x),4],strict=True)
            self.interpreter.allocate_tensors();self.batch=len(x)
        inp=self.interpreter.get_input_details()[0]
        out=self.interpreter.get_output_details()[0]
        if inp["dtype"]==np.int8:
            scale,z=inp["quantization"]
            if scale<=0: raise ValueError("invalid quantization scale")
            q=np.clip(np.rint(x/scale)+z,-128,127).astype(np.int8)
        else: q=x
        self.interpreter.set_tensor(inp["index"],q)
        self.interpreter.invoke()
        p=self.interpreter.get_tensor(out["index"])
        if out["dtype"]==np.int8:
            scale,z=out["quantization"]
            if scale<=0: raise ValueError("invalid output scale")
            p=(p.astype(np.float32)-z)*scale
        return checked_output(p,len(x))
    def saturation_fraction(self,x):
        i=self.interpreter.get_input_details()[0]
        if i["dtype"]!=np.int8:return 0.0
        if self.normalization is not None:
            mean,scale=self.normalization
            x=(x-mean)/scale
        s,z=i["quantization"]; q=np.rint(x/s)+z
        return float(np.mean((q< -128)|(q>127)))


def run(converter_python,converter_pythonpath=None):
    import importlib.metadata as md
    m,t,_,_=train();x,y,_=make_split("test");ref=predict(m,x)
    arrays={"mean":m.mean.numpy(),"scale":m.scale.numpy(),"calibration":make_split("calibration")[0]}
    for i in (0,2,4):
        arrays[f"w{i}"]=m.layers[i].weight.detach().numpy()
        arrays[f"b{i}"]=m.layers[i].bias.detach().numpy()
    with TemporaryDirectory(prefix="handbook-lite-") as d:
        root=Path(d);np.savez(root/"weights.npz",**arrays)
        env=os.environ.copy();env.pop("PYTHONPATH",None)
        if converter_pythonpath:env["PYTHONPATH"]=converter_pythonpath
        env.update(TF_NUM_INTEROP_THREADS="2",TF_NUM_INTRAOP_THREADS="2",OMP_NUM_THREADS="2")
        completed=subprocess.run([converter_python,"-m","projects.deployment.lite_convert",
                                  str(root/"weights.npz"),str(root)],env=env,check=True,
                                  capture_output=True,text=True,timeout=180)
        results={}
        for variant in ("fp32","int8","int8_normalized"):
            path=root/f"{variant}.tflite"
            normalization=(arrays["mean"],arrays["scale"]) if variant=="int8_normalized" else None
            fn=Lite(path,normalization)
            results[variant]={"bytes":path.stat().st_size,**compare(fn,ref,x,y,t),
                              "input_saturation_fraction":fn.saturation_fraction(x)}
    return {"litert":md.version("ai-edge-litert"),"tensorflow":completed.stdout.strip(),
            "warning":"Per-tensor INT8 raw features share a scale. Small-unit measurements can lose resolution.",
            "variants":results}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--converter-python",default=sys.executable)
    p.add_argument("--converter-pythonpath");a=p.parse_args()
    print(json.dumps(run(a.converter_python,a.converter_pythonpath),indent=2))
