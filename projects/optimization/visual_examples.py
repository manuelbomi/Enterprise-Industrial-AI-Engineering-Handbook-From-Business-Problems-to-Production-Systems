"""Regenerate SVG figures from executed raw Volume 07 JSON evidence."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from projects.optimization.production import USAGE,CAPACITY,MARGIN

COLORS={"lift_frame":"#336db0","truck_body":"#e59635","service_module":"#299c87","prototype":"#8c70b3"}


def load(directory,name):
    return json.loads((Path(directory)/f"{name}.json").read_text())


def generate(report_dir,output):
    """Use actual recorded plans; the original fixture is static, not field data."""
    production=load(report_dir,"production")
    scheduling=load(report_dir,"scheduling")
    inventory=load(report_dir,"inventory")
    queueing=load(report_dir,"queueing")
    plt.rcParams.update({"svg.fonttype":"none","svg.hashsalt":"volume07","font.size":10})
    fig,axes=plt.subplots(2,2,figsize=(12,9.5),layout="constrained")
    ax=axes[0,0]
    a=np.linspace(0,40,300)
    for name,coeff,cap in zip(("fabrication / test","assembly"),USAGE[:2],CAPACITY[:2]):
        ax.plot(a,(cap-coeff[0]*a)/coeff[1],label=name,alpha=.8)
    max_b=np.minimum.reduce([(cap-coeff[0]*a)/coeff[1] for coeff,cap in zip(USAGE,CAPACITY)])
    ax.fill_between(a,0,np.maximum(0,max_b),alpha=.15,color="#286b95")
    # Only integer multiples of batch sizes are feasible production quantities.
    feasible=np.array([(x,y) for x in range(0,41,4) for y in range(0,41,6)
                       if (USAGE@np.array([x,y])<=CAPACITY).all()])
    ax.scatter(feasible[:,0],feasible[:,1],s=14,c="#506981",label="feasible batch points")
    for label,key,marker,c in [("LP relaxation","relaxation","X","#bd6929"),("MILP","integer","*","#24795e")]:
        x,y=production[key]["units"]
        ax.scatter(x,y,s=115,marker=marker,c=c,label=label,zorder=5)
    ax.set(xlim=(0,42),ylim=(0,42),xlabel="A physical units",ylabel="B physical units",
           title="LP upper bound vs. indivisible lots")
    ax.legend(fontsize=8,ncol=2,loc="upper right")
    ax=axes[0,1]; machines=["weld","paint","assembly"]
    for m,y in zip(machines,range(3)):
        for start,end in scheduling["machine_breaks"][m]:
            ax.barh(y,end-start,left=start,color="#c9cdd1",height=.48,hatch="///")
    seen=set()
    for op in scheduling["optimized"]["schedule"]:
        name=op["job"]; start=op["start_h"]; end=op["end_h"]
        ax.barh(machines.index(op["machine"]),end-start,left=start,height=.48,
                color=COLORS[name],label=name.replace("_"," ") if name not in seen else None)
        seen.add(name)
    ax.set(yticks=range(3),yticklabels=machines,xlabel="hour",
           title="CP-SAT plan (hatched = maintenance)")
    ax.invert_yaxis(); ax.legend(fontsize=8,ncol=4,loc="upper center",bbox_to_anchor=(.5,-.20))
    ax=axes[1,0]
    p=inventory["origins"][0]["policies"]
    names=["mean_demand","expected","robust","cvar"]
    x=np.arange(len(names))
    ax.bar(x-.18,[p[n]["fresh_paths"]["average_cost_usd"] for n in names],width=.36,label="Mean cost",color="#286b95")
    ax.bar(x+.18,[p[n]["fresh_paths"]["empirical_cvar_usd"] for n in names],width=.36,label="CVaR 90%",color="#e59635")
    ax.set(xticks=x,xticklabels=["Mean demand","Expected","Robust","CVaR"],ylabel="USD (synthetic)",
           title="Inventory: 500 fresh conditional paths, origin 84")
    ax.set_ylim(0,1.22*max(p[n]["fresh_paths"]["empirical_cvar_usd"] for n in names))
    ax.legend(fontsize=8)
    ax=axes[1,1]; x=np.arange(2)
    for i,(regime,label,c) in enumerate([("exponential","Exponential arrivals","#286b95"),("bursty","Bursty arrivals","#e59635")]):
        rows=[queueing["results"][regime][str(k)]["mean_wait_min"] for k in (2,3)]
        means=np.array([r["mean"] for r in rows]); lo=np.array([r["ci95"][0] for r in rows])
        hi=np.array([r["ci95"][1] for r in rows])
        ax.bar(x+(.34*i-.17),means,width=.34,yerr=[means-lo,hi-means],capsize=4,label=label,color=c)
    ax.set(xticks=x,xticklabels=["2 stations","3 stations"],ylabel="Mean wait (min)",
           title="16 paired replications, 95% t intervals")
    ax.legend(fontsize=8)
    fig.suptitle("Optimization evidence • synthetic teaching fixtures",fontsize=15,fontweight="bold")
    output=Path(output); output.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(output,metadata={"Date":None})
    plt.close(fig)
    if output.suffix==".svg":
        output.write_text("\n".join(line.rstrip() for line in output.read_text().splitlines())+"\n")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--report-dir",default="reports/volume-07")
    ap.add_argument("--output",default="outputs/optimization-diagnostics.svg")
    args=ap.parse_args()
    generate(args.report_dir,args.output)
