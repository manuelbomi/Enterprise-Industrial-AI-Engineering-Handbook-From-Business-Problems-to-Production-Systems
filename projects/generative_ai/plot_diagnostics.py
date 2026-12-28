"""Render actual local results, not illustrative performance estimates."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
matplotlib.rcParams["svg.fonttype"]="none"
matplotlib.rcParams["svg.hashsalt"]="volume-08"
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
REPORT=ROOT/"reports"/"volume-08"


def load(name):
    return json.loads((REPORT/f"{name}.json").read_text())


def main():
    retrieval=load("retrieval")["metrics"]
    dense=load("dense_encoder")
    lm=load("instruction_tuning")
    vlm=load("vision_language")
    quant=load("quantization")
    fig,axes=plt.subplots(2,2,figsize=(13.8,8.4),layout="constrained")
    fig.suptitle("Volume 08 | Measured synthetic CPU experiments",fontsize=19,fontweight="bold")
    navy="#21618c"; teal="#2a9d8f"; orange="#c76d35"
    labels=["BM25","LSA","Hybrid","Rerank","BERT\ninitial","BERT\ntrained"]
    rows=[retrieval[k] for k in ("bm25","lsa","hybrid","rerank")]+[dense[k] for k in ("untrained_bert_faiss","trained_bert_faiss")]
    x=np.arange(len(rows))
    axes[0,0].bar(x-.18,[r["recall_at_1"] for r in rows],.36,label="Recall@1",color=navy)
    axes[0,0].bar(x+.18,[r["recall_at_5"] for r in rows],.36,label="Recall@5",color=teal)
    axes[0,0].set_xticks(x,labels); axes[0,0].legend(loc="upper center",bbox_to_anchor=(.5,-.18),ncol=2,frameon=False)
    axes[0,0].set_title("48 held-out retrieval questions")
    names=["Base","Full SFT","LoRA","Exact parser"]
    accuracy=[lm[k]["exact_value_eos_accuracy"] for k in ("base_lm","full_sft","lora_sft")]+[lm["extractive_baseline_accuracy"]]
    axes[0,1].bar(names,accuracy,color=[navy,navy,teal,orange])
    axes[0,1].set_title("104 held-out tiny LM extraction prompts")
    for i,v in enumerate(accuracy):
        axes[0,1].text(i,v+.025,f"{v:.1%}",ha="center")
    names=["IID","Unseen pairs","Blank images"]
    datasets=[vlm[k] for k in ("heldout_iid","unseen_shape_color_pairs","blank_image_ablation")]
    x=np.arange(3)
    axes[1,0].bar(x-.18,[r["accuracy"] for r in datasets],.36,label="Accuracy",color=navy)
    axes[1,0].bar(x+.18,[r["confidence_0_8_coverage"] for r in datasets],.36,label="Confidence ≥ .8",color=orange)
    axes[1,0].set_xticks(x,names); axes[1,0].set_title("Visual QA: confidence is not reliability")
    axes[1,0].legend(loc="upper center",bbox_to_anchor=(.5,-.18),ncol=2,frameon=False)
    rows=quant["quantization"]
    labels=["FP32 reference","8-bit","4-bit"]
    storage=[1]+[rows[k]["total_bytes"]/quant["fp32_bytes"] for k in ("8","4")]
    agreement=[1]+[rows[k]["top1_agreement"] for k in ("8","4")]
    x=np.arange(3)
    axes[1,1].bar(x-.18,storage,.36,label="Storage / FP32",color=teal)
    axes[1,1].bar(x+.18,agreement,.36,label="Top-1 agreement",color=navy)
    axes[1,1].set_xticks(x,labels); axes[1,1].set_title("Quantized matrix: memory–quality trade-off")
    axes[1,1].legend(loc="upper center",bbox_to_anchor=(.5,-.18),ncol=2,frameon=False)
    for ax in axes.flat:
        ax.set_ylim(0,1.13); ax.set_ylabel("Fraction"); ax.grid(axis="y",alpha=.22)
        ax.spines[["top","right"]].set_visible(False)
    output=Path(__file__).with_name("diagnostics.svg")
    fig.savefig(output,metadata={"Date":None})
    # Matplotlib inserts harmless trailing spaces in path commands; strip
    # them so the generated diagram passes the repository diff checks.
    output.write_text("\n".join(line.rstrip() for line in output.read_text().splitlines())+"\n")
    plt.close(fig)


if __name__=="__main__":
    main()
