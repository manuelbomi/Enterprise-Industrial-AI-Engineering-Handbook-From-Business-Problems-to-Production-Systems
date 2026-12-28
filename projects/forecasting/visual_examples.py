"""Regenerate the handbook's synthetic forecast diagnostics without real data."""
import argparse
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from projects.forecasting.data import generate, asof_series
from projects.forecasting.point import intermittent
from projects.forecasting.probabilistic import forecast_paths


def plot(output):
    panel = generate()
    plt.rcParams.update({"svg.fonttype":"none","svg.hashsalt":"volume06","font.size":10})
    fig, axes = plt.subplots(3,1,figsize=(10,8),layout="constrained")
    for segment in ("dense","seasonal","intermittent","lumpy","declining"):
        y = asof_series(panel,segment+"-01",96)
        axes[0].plot(np.arange(96),y,label=segment,alpha=.8)
    axes[0].axvline(72,color="#555555",linestyle="--",label="test begins")
    axes[0].set(title="Five simulated demand patterns",ylabel="units / month")
    axes[0].legend(ncol=3,fontsize=8)
    y = [0,0,12,0,0,8,0,0,0,15,0,0]+[0]*18
    for method in ("Croston","SBA","TSB"):
        axes[1].plot(np.arange(1,len(y)+1),[intermittent(y[:i],1,method)[0] for i in range(1,len(y)+1)],
                     label=method)
    axes[1].axvline(10,color="#555555",linestyle="--",label="last purchase")
    axes[1].set(title="Intermittent demand: TSB decays after repeated zero observations",
                ylabel="next-month rate")
    axes[1].legend(ncol=4,fontsize=8)
    sku,origin = "seasonal-01",90
    history=asof_series(panel,sku,96)
    paths=forecast_paths(panel,sku,origin,6,800)
    q=np.quantile(paths,[.1,.5,.9],axis=0)
    x=np.arange(origin,96)
    axes[2].plot(np.arange(66,origin),history[66:origin],label="observed at issuance",color="#286b95")
    axes[2].fill_between(x,q[0],q[2],alpha=.28,color="#e09f43",label="P10–P90")
    axes[2].plot(x,q[1],label="P50",color="#ad6b10")
    axes[2].plot(x,history[origin:],marker="o",label="holdout actual",color="#222222")
    axes[2].axvline(origin-.5,color="#555555",linestyle="--")
    axes[2].set(title="Fixed final fold: uncertainty is measured, not guaranteed",
                xlabel="month index (0 = Jan 2019)",ylabel="units / month")
    axes[2].legend(ncol=2,fontsize=8)
    output=Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(output,metadata={"Date":None})
    plt.close(fig)
    output.write_text("\n".join(line.rstrip() for line in output.read_text().splitlines())+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",default="outputs/forecast-diagnostics.svg")
    plot(parser.parse_args().output)
