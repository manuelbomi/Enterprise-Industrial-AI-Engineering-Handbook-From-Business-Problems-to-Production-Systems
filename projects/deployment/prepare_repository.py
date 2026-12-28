"""Generate a disposable Triton ONNX model repository for the vendor recipe.

Require a new directory outside the Git repository. The raw model endpoint is
NOT the authenticated advisory service; use only synthetic data, loopback and
an approved isolated lab. No server starts here.
"""
import argparse
import shutil
from pathlib import Path
from projects.deployment.model import train,export


def prepare(destination):
    destination=Path(destination).resolve()
    source_root=Path(__file__).resolve().parents[2]
    if destination.is_relative_to(source_root):
        raise ValueError("use a new artifact directory outside the repository")
    destination.mkdir(mode=0o700,parents=False,exist_ok=False)
    root=destination/"hydraulic_risk"
    (root/"1").mkdir(parents=True)
    model,threshold,_,_=train()
    meta=export(model,root/"1"/"model.onnx")
    shutil.copyfile(Path(__file__).parent/"recipes"/"config.pbtxt",root/"config.pbtxt")
    return {"directory":str(destination),"threshold":threshold,"export":meta}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("destination");a=p.parse_args()
    print(prepare(a.destination))
