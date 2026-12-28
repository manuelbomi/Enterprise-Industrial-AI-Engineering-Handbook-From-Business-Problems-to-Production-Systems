"""Regenerate original SVG diagrams from observed synthetic results."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from projects.robotics.mapping import map_experiment, graph_experiment, RESOLUTION
from projects.robotics.planning import navigation_grid, search

matplotlib.rcParams["svg.fonttype"]="none"
matplotlib.rcParams["svg.hashsalt"]="volume-09"
ROOT=Path(__file__).resolve().parents[2]
DIR=Path(__file__).parent
REPORT=ROOT/"reports"/"volume-09"
NAVY="#21618c"; TEAL="#2a9d8f"; AMBER="#c26c36"; GRAY="#7791a1"


def load(name):
    return json.loads((REPORT/f"{name}.json").read_text())


def save(fig,name):
    output=DIR/name
    fig.savefig(output,metadata={"Date":None})
    output.write_text("\n".join(line.rstrip() for line in output.read_text().splitlines())+"\n")
    plt.close(fig)


def diagnostics():
    fig,axs=plt.subplots(2,2,figsize=(13.7,8.5),layout="constrained")
    fig.suptitle("Volume 09 | Measured synthetic robotics experiments",fontsize=19,fontweight="bold")
    data=load("localization")["mean_over_seeds"]; keys=["nominal","degraded","blackout"]; x=np.arange(3)
    for i,(method,label,color) in enumerate([("wheel_only","Wheel only",GRAY),("ekf_ungated","Ungated EKF",AMBER),("ekf_gated","Gated EKF",TEAL)]):
        axs[0,0].bar(x+(i-1)*.26,[data[k][method]["position_rmse_m"] for k in keys],.25,label=label,color=color)
    axs[0,0].set_xticks(x,["Nominal","Slip/outliers","Blackout"])
    axs[0,0].set_yscale("log");axs[0,0].set_ylabel("Position RMSE (m, log scale)")
    axs[0,0].set_title("Localization: paired simulation seeds")
    axs[0,0].legend(loc="upper center",bbox_to_anchor=(.5,-.16),ncol=3,frameon=False)
    data=load("perception")["mean_over_seeds"];x=np.arange(2)
    for i,(method,label,color) in enumerate([("lidar_only","LiDAR",GRAY),("lidar_radar","LiDAR/radar",NAVY),("all_ungated","All ungated",AMBER),("all_gated","All gated",TEAL)]):
        axs[0,1].bar(x+(i-1.5)*.19,[data[k][method]["position_rmse_m"] for k in ("nominal","occlusion")],.18,label=label,color=color)
    axs[0,1].set_xticks(x,["Nominal","LiDAR occlusion + radar outliers"])
    axs[0,1].set_ylabel("Position RMSE (m)")
    axs[0,1].set_title("Target tracking: sensor modalities")
    axs[0,1].legend(loc="upper center",bbox_to_anchor=(.5,-.16),ncol=2,frameon=False)
    data=load("control")["speed_control_summary"];x=np.arange(2)
    for i,(method,label,color) in enumerate([("p","P",GRAY),("pid","PID",NAVY),("mpc","MPC",TEAL)]):
        axs[1,0].bar(x+(i-1)*.26,[data[k][method]["mean_speed_rmse_m_s"] for k in ("nominal","load_shift")],.25,label=label,color=color)
    axs[1,0].set_xticks(x,["Nominal","Load shift"])
    axs[1,0].set_ylabel("Speed RMSE (m/s)");axs[1,0].set_title("Toy plant: controller comparison")
    axs[1,0].legend(loc="upper center",bbox_to_anchor=(.5,-.16),ncol=3,frameon=False)
    rows=load("physics_sim")["trials"]
    names=[f"{r['integrator']}\n{r['dt_s']} s" for r in rows]
    axs[1,1].bar(names,[r["max_relative_energy_error"] for r in rows],color=[AMBER,TEAL,AMBER,TEAL])
    axs[1,1].set_yscale("log");axs[1,1].set_ylabel("Max relative energy error (log scale)")
    axs[1,1].set_title("Actual MuJoCo passive pendulum")
    for ax in axs.flat:
        ax.grid(axis="y",alpha=.20);ax.spines[["right","top"]].set_visible(False)
    save(fig,"diagnostics.svg")


def navigation():
    _,mapper,_=map_experiment();status=mapper.navigation_map()
    valid,clear=navigation_grid(status)
    plan=search(valid,clear,(3,4),(36,52))
    changed=status.copy(); obstacle=plan.cells[len(plan.cells)//2];changed[obstacle]=1
    valid2,clear2=navigation_grid(changed);replan=search(valid2,clear2,(3,4),(36,52))
    truth,paths,_=graph_experiment()
    fig,axs=plt.subplots(1,2,figsize=(13.7,5.9),layout="constrained",gridspec_kw={"width_ratios":[1.25,1]})
    fig.suptitle("Volume 09 | Map evidence, route revision and pose-graph failure",fontsize=18,fontweight="bold")
    ax=axs[0]
    ax.imshow(changed,origin="lower",cmap=ListedColormap(["#a9b7c2","#f5f9fb","#263f54"]),vmin=-1,vmax=1,
              extent=(0,status.shape[1]*RESOLUTION,0,status.shape[0]*RESOLUTION))
    for route,label,color,style in [(plan,"Old route (invalid)",AMBER,"--"),(replan,"Audited replan",TEAL,"-")]:
        xy=(np.array(route.cells)[:,::-1]+.5)*RESOLUTION
        ax.plot(xy[:,0],xy[:,1],style,color=color,lw=2.2,label=label)
    obs=(np.array(obstacle)[::-1]+.5)*RESOLUTION
    ax.scatter(*obs,marker="x",s=110,c="#bd362c",linewidths=2.5,label="New blocked cell",zorder=4)
    ax.set_xlabel("Map x (m)");ax.set_ylabel("Map y (m)");ax.set_title("Known synthetic poses; free / occupied / unknown")
    ax.legend(loc="upper center",bbox_to_anchor=(.5,-.16),ncol=2,frameon=False)
    ax=axs[1]
    ax.plot(truth[:,0],truth[:,1],color="#222",lw=2.3,label="Generated truth")
    for key,color,label,style in [("odometry",GRAY,"Odometry","--"),("loop_corrected",TEAL,"Good loop","-"),("false_loop_linear",AMBER,"False loop","--"),("false_loop_robust",NAVY,"Robust false loop",":")]:
        p=paths[key];ax.plot(p[:,0],p[:,1],style,color=color,lw=2,label=label)
    ax.set_aspect("equal",adjustable="datalim");ax.grid(alpha=.2)
    ax.set_xlabel("World x (m)");ax.set_ylabel("World y (m)");ax.set_title("A solved graph can still be wrong")
    ax.legend(loc="upper center",bbox_to_anchor=(.5,-.16),ncol=2,frameon=False)
    save(fig,"navigation-example.svg")


if __name__=="__main__":
    diagnostics()
    navigation()
