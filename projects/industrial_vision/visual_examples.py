"""Recreate two original synthetic diagnostic figures without external assets.

Run from root: python -m projects.industrial_vision.visual_examples --output outputs/figures
"""
import argparse
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import signal
from projects.signal_iot.spectral import SAMPLE_RATE
from projects.industrial_vision.data import generate
from projects.industrial_vision.segmentation import fixture_residual

matplotlib.rcParams["svg.fonttype"]="none"
matplotlib.rcParams["svg.hashsalt"]="industrial-ai-handbook"


def run(output):
    output=Path(output)
    output.mkdir(parents=True,exist_ok=False)
    t=np.arange(1024)/SAMPLE_RATE
    x=np.sin(2*np.pi*40*t)+.4*np.sin(2*np.pi*160*t)
    f,psd=signal.periodogram(x,fs=SAMPLE_RATE,window="hann",scaling="density")
    fig,axes=plt.subplots(1,2,figsize=(10,3.1),layout="constrained")
    axes[0].plot(t[:256],x[:256],color="#236a92")
    axes[0].set(title="Synthetic waveform (first 0.125 s)",xlabel="Time (s)",ylabel="Acceleration (m/s²)")
    axes[1].plot(f,psd,color="#236a92")
    axes[1].set(xlim=(0,220),title="Hann spectrum: 40 Hz and 160 Hz",xlabel="Frequency (Hz)",ylabel="PSD ((m/s²)²/Hz)")
    for ax in axes: ax.grid(alpha=.2)
    fig.savefig(output/"spectral-example.svg",metadata={"Date":None})
    plt.close(fig)
    x,m,y=generate()[1]
    i=np.flatnonzero(y)[0]
    s=fixture_residual(x[i:i+1])[0,0]
    fig,axes=plt.subplots(1,3,figsize=(9,3.2),layout="constrained")
    for ax,im,title,cm in zip(axes,(x[i,0],m[i,0],s),
                             ("Synthetic surface","Exact generated mask","Fixture-aware residual"),
                             ("gray","gray","magma")):
        ax.imshow(im,cmap=cm,vmin=0,vmax=1 if cm=="gray" else .4,interpolation="nearest")
        ax.set_title(title,fontsize=11)
        ax.axis("off")
    fig.savefig(output/"surface-example.svg",metadata={"Date":None})
    plt.close(fig)
    # Matplotlib writes trailing spaces inside path data; keep generated
    # SVG readable and reproducible under repository diff checks.
    for path in output.glob("*.svg"):
        path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines())+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True)
    run(parser.parse_args().output)
