"""Run each independent capstone, capturing actual local wall time."""
import argparse
import importlib
import json
from pathlib import Path
import time

NAMES=("maintenance","quality","inventory","supply_chain","lifecycle","warehouse","platform")


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output-dir",type=Path,default=None)
    args=p.parse_args()
    if args.output_dir:args.output_dir.mkdir(parents=True,exist_ok=True)
    for name in NAMES:
        start=time.perf_counter()
        result=importlib.import_module("projects.capstones."+name).run()
        result["local_wall_seconds"]=time.perf_counter()-start
        if args.output_dir:
            (args.output_dir/f"{name}.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
        print(name, "completed", f"{result['local_wall_seconds']:.3f} seconds",flush=True)


if __name__=="__main__":main()
