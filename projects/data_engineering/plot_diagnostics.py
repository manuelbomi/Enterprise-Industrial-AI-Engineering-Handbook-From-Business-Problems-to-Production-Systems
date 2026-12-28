"""Regenerate the observed benchmark graphic from raw report JSON."""
from __future__ import annotations

import json
from pathlib import Path


def run():
    import matplotlib
    matplotlib.use("Agg")
    matplotlib.rcParams["svg.fonttype"]="none"  # editable labels, compact SVG
    matplotlib.rcParams["svg.hashsalt"]="handbook-volume-10"
    import matplotlib.pyplot as plt

    here=Path(__file__).resolve().parent
    evidence=here.parents[1]/"reports"/"volume-10"
    def load(name):
        return json.loads((evidence/(name+".json")).read_text())
    layout=load("layout_benchmark")["results"]
    qa=load("quality")
    join=load("medallion")
    colors=["#607d98","#27877e"]
    fig,axes=plt.subplots(2,2,figsize=(12,7.6),constrained_layout=True)
    fig.suptitle("Volume 10 | Measured synthetic data engineering experiments",fontsize=17,fontweight="bold")
    ax=axes[0,0]
    bars=ax.bar(["Shuffled single file","Date partitioned"],[r["candidate_file_bytes"]/1e6 for r in layout.values()],color=colors)
    ax.bar_label(bars,fmt="%.3f")
    ax.set_ylim(0,2.05); ax.set_ylabel("Candidate compressed MB")
    ax.set_title("120,000 rows: one-day predicate")
    ax.text(.5,-.22,"Metadata candidates, not actual disk/billed bytes",transform=ax.transAxes,ha="center",fontsize=9)
    ax=axes[0,1]
    bars=ax.bar(["Shuffled single file","Date partitioned"],[r["warm_median_seconds"]*1000 for r in layout.values()],color=colors)
    ax.bar_label(bars,fmt="%.2f")
    ax.set_ylim(0,max(b.get_height() for b in bars)*1.28);ax.set_ylabel("Median warm query (ms)")
    ax.set_title("Same query and answer; one local run")
    ax=axes[1,0]
    bars=ax.bar(["Clean","One asset outage"],[qa[mode]["completeness"]*100 for mode in ("clean","degraded")],color=["#27877e","#b45939"])
    for bar in bars:
        ax.text(bar.get_x()+bar.get_width()/2, 104, f"{bar.get_height():.2f}%",ha="center",va="bottom")
    ax.axhline(99,color="#b45939",linestyle="--",label="Illustrative 99% SLO")
    ax.set_ylim(0,112);ax.set_ylabel("Expected sample slots observed (%)");ax.set_title("Completion gate detects missing readings")
    ax.legend(loc="lower center")
    ax=axes[1,1]
    total=join["gold_decisions"]
    bars=ax.bar(["Event time only","Event + availability"],[total-join["event_time_only_wrong_counts"],join["oracle_matches"]],color=["#b45939","#27877e"])
    ax.bar_label(bars,fmt="%d");ax.set_ylim(0,total*1.2);ax.set_ylabel("Decision counts matching oracle")
    ax.set_title("Avoid delayed-arrival leakage")
    for ax in axes.flat:
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",alpha=.18)
        ax.set_axisbelow(True)
    filename=here/"diagnostics.svg"
    fig.savefig(filename,metadata={"Date":None})
    filename.write_text("\n".join(line.rstrip() for line in filename.read_text().splitlines())+"\n")
    plt.close(fig)


if __name__=="__main__":
    run()
