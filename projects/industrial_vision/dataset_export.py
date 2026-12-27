"""Export synthetic surfaces to YOLO detection and COCO instance-mask formats.

No third-party training invocation, network fetch, or external data.
Run: python -m projects.industrial_vision.dataset_export --output outputs/surface-demo
The output directory must be new. Inspect sample labels before training.
"""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np
from projects.industrial_vision.data import generate


def runs_rle(mask):
    """COCO uncompressed RLE in column-major order, starting with zeros."""
    flat=np.asarray(mask,dtype=np.uint8).ravel(order="F")
    counts=[]
    prior=0
    length=0
    for pixel in flat:
        if pixel==prior:
            length+=1
        else:
            counts.append(length)
            prior=int(pixel)
            length=1
    counts.append(length)
    return {"size":list(mask.shape),"counts":counts}


def export(output,counts=(300,90,120)):
    output=Path(output)
    output.mkdir(parents=True,exist_ok=False)  # never overwrite existing assets
    for split,(images,masks,_) in zip(("train","val","test"),generate(counts=counts)):
        image_dir=output/"images"/split
        label_dir=output/"labels"/split
        image_dir.mkdir(parents=True)
        label_dir.mkdir(parents=True)
        coco={"images":[],"annotations":[],"categories":[{"id":1,"name":"surface_defect"}]}
        for i,(image,mask) in enumerate(zip(images,masks),1):
            filename=f"{i:05d}.png"
            height,width=mask.shape[1:]
            if not cv2.imwrite(str(image_dir/filename),(image[0]*255).astype(np.uint8)):
                raise OSError("Could not write image")
            coco["images"].append({"id":i,"file_name":filename,"width":width,"height":height})
            num,components,stats,_=cv2.connectedComponentsWithStats(mask[0].astype(np.uint8))
            lines=[]
            for j in range(1,num):
                x,y,w,h,area=map(int,stats[j])
                # YOLO expects class and center/width/height normalized to [0,1].
                lines.append(f"0 {(x+w/2)/width:.8f} {(y+h/2)/height:.8f} {w/width:.8f} {h/height:.8f}")
                # COCO uses absolute xywh, positive category ID and an RLE mask.
                coco["annotations"].append({"id":len(coco["annotations"])+1,"image_id":i,
                    "category_id":1,"bbox":[x,y,w,h],"area":area,"iscrowd":0,
                    "segmentation":runs_rle(components==j)})
            (label_dir/f"{i:05d}.txt").write_text("\n".join(lines)+("\n" if lines else ""))
        (output/f"{split}.coco.json").write_text(json.dumps(coco))
    # Use JSON-quoted absolute root to safely handle paths containing spaces.
    (output/"dataset.yaml").write_text("path: "+json.dumps(str(output.resolve()))+
        "\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n  0: surface_defect\n")
    return {"synthetic":True,"train_val_test":list(counts),"output":str(output)}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    print(json.dumps(export(args.output),indent=2))
