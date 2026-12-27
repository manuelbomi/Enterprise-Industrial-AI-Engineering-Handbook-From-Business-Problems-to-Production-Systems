# Specialist computer-vision frameworks — implementation and deployment recipes

These are **reference recipes** checked against the linked documentation on
2026-12-27; the GPU/third-party integrations have not been executed here.
Use a separate pinned environment, approved checkpoints, local paths and
representative real/authorized samples. Do not infer production readiness
from a successful import or model export. No external assets are bundled.

## A. Ultralytics YOLO and RT-DETR

Use known defect/assembly classes and boxes. For unseen defect families
use normal-only anomaly detection instead. Generate our standalone data:

~~~bash
python -m projects.industrial_vision.dataset_export --output outputs/surface-demo
~~~

Dataset contains independent folders, zero-indexed classes and normalized
center/size labels. A detector trained on COCO categories cannot recognize
your industrial connector merely by naming it; obtain verified annotation.
The adapter exports its original seed-42 test split; don't mix with the
segmentation benchmark's seed-2026 final holdout.

~~~python
# Reference only: in a compatible Ultralytics environment.
# YAML initializes architecture without deliberately downloading a checkpoint.
# For actual transfer learning use a locally approved .pt artifact.
from ultralytics import YOLO, RTDETR

data = "outputs/surface-demo/dataset.yaml"
yolo = YOLO("yolo11n.yaml")
yolo.train(data=data, epochs=30, imgsz=320, batch=8, pretrained=False,
           project="outputs/detector", name="yolo", workers=0, seed=42)
# Load the validation-selected artifact, never choose based on final test.
best = YOLO("outputs/detector/yolo/weights/best.pt")
metrics = best.val(data=data, split="test")
best.export(format="onnx", imgsz=320)

# RT-DETR is typically heavier; train separately with an appropriate GPU.
detr = RTDETR("rtdetr-l.yaml")
detr.train(data=data, epochs=30, imgsz=320, batch=4, pretrained=False,
           project="outputs/detector", name="detr", workers=0, seed=42)
# Apply identical final test and deployment benchmark protocol.
~~~

Some frameworks fetch ancillary resources or pretrained weights even if not
expected; use approved offline cache and isolate network access. Pin exact
Ultralytics/Torch/CUDA versions once the integration is tested. Architectures
and supported exports vary by release. Measure mAP50:95, per-class
precision/recall, false holds per part, tiny-defect recall, p95 end-to-end
latency, GPU memory and energy. Detection confidence may not be calibrated.
A two-stage detector is an alternative when throughput is less critical.
Official docs: [detection data format](https://docs.ultralytics.com/datasets/detect/),
[RT-DETR](https://docs.ultralytics.com/models/rtdetr/).

## B. MMDetection 3.x — Mask R-CNN / COCO

Use the exported COCO JSON for boxes/instance masks (inspect RLE support of
your installed dataset pipeline). Install mutually supported mmengine,
mmcv, PyTorch and mmdetection; don't reuse old 2.x config blindly. In version
3.x, adapt release-compatible base config with dataset metadata and class
heads. This **fragment** assumes base config and dataset root are provided:

~~~python
# Place in a compatible MMDetection config directory; base path is release-specific.
_base_ = "./mask-rcnn_r50_fpn_1x_coco.py"
classes = ("surface_defect",)
root = "/absolute/path/to/outputs/surface-demo/"
model = dict(roi_head=dict(bbox_head=dict(num_classes=1),
                           mask_head=dict(num_classes=1)))

train_dataloader = dict(dataset=dict(
    data_root=root, ann_file="train.coco.json",
    data_prefix=dict(img="images/train/"),
    metainfo=dict(classes=classes)))
val_dataloader = dict(dataset=dict(
    data_root=root, ann_file="val.coco.json",
    data_prefix=dict(img="images/val/"),
    metainfo=dict(classes=classes)))
test_dataloader = dict(dataset=dict(
    data_root=root, ann_file="test.coco.json",
    data_prefix=dict(img="images/test/"),
    metainfo=dict(classes=classes)))
val_evaluator = dict(ann_file=root+"val.coco.json", metric=["bbox", "segm"])
test_evaluator = dict(ann_file=root+"test.coco.json", metric=["bbox", "segm"])
~~~

Set safe batch size, training epochs, workspace and explicit pretrained
initialization/local checkpoint in the resolved full config. Validate masks
via dataset visualization, then run (paths are examples, not bundled files):

~~~bash
python tools/train.py configs/industrial_mask_rcnn.py
python tools/test.py configs/industrial_mask_rcnn.py work_dirs/industrial_mask_rcnn/best.pth
~~~

Do not assume the checkpoint is literally named best.pth: use the verified
validation-selected artifact. Mask head preserves instance identity whereas
U-Net semantic pixels may merge defects. Review [MMDetection 3.3 dataset
customization](https://mmdetection.readthedocs.io/en/main/advanced_guides/customize_dataset.html).

## C. PatchCore and EfficientAD via Anomalib

Use a folder of **verified normal** training images and independent
normal/abnormal calibration/evaluation sets. If you prepare synthetic
data using `generate(counts=(180,90,120),prevalences=(0,.4,.45))`, write
only the first set to normal training; put separate later images and
defect masks in the appropriate folder structure. Reserve final test set
outside the data module used for threshold selection. In practice use
MVTec AD-style folder layout, class/lot-specific normal coverage and
confirmed defect annotations. Inspect the datamodule split before fitting.

~~~python
# Reference API, check installed Anomalib release and folder/mask convention.
from anomalib.data import Folder
from anomalib.models import Patchcore, EfficientAd
from anomalib.engine import Engine

data = Folder(name="surface", root="approved/inspection",
              normal_dir="train/good", abnormal_dir="validation/bad",
              normal_test_dir="validation/good", train_batch_size=1,
              eval_batch_size=1)
patch = Patchcore(backbone="wide_resnet50_2",
                  layers=["layer2", "layer3"], coreset_sampling_ratio=.1)
Engine(max_epochs=1).fit(model=patch, datamodule=data)

# Separate run; EfficientAD may need approved pretrained teacher and
# auxiliary natural-image dataset according to release-specific training.
efficient = EfficientAd()
Engine(max_epochs=50).fit(model=efficient, datamodule=data)
~~~

PatchCore memory footprint scales with stored feature patches, dimensions
and coreset. EfficientAD trades memory bank search for learned feature
comparison and global anomaly context. Calibrate threshold independently on
known-good validation; evaluate image and pixel AP, false review burden and
recall on untouched test. Use supported export formats only after numerical
comparison; anomaly map resize/interpolation and preprocessing must match.
The tiny local patch-memory and teacher-student examples are not these
published implementations. See [PatchCore reference](https://anomalib.readthedocs.io/en/latest/markdown/guides/reference/models/image/patchcore.html)
and [EfficientAD reference](https://anomalib.readthedocs.io/en/latest/markdown/guides/reference/models/image/efficient_ad.html).

## D. NVIDIA TAO and edge deployment

TAO supports transfer learning via release-specific training/export specs.
For example DINO 7.3 documentation expects COCO annotations, category IDs
starting at 1; use class count convention specified by the architecture
(including background where required). Stage the exported images/JSON and
approved pretrained artifact in an isolated GPU environment. Use the
official release-specific spec template, update input roots, classes,
input dimensions and experiment output, then inspect CLI help before any
training. The following are illustrative launcher commands, not validated
on a GPU or guaranteed across releases:

~~~bash
tao model dino train --help
tao model dino train -e /workspace/specs/approved_dino_train.yaml
tao model dino export --help
~~~

Validate evaluation/inference/export using the exact version's DINO docs
rather than guessing flags or reusing an incompatible CUDA image.
See [TAO DINO 7.3](https://docs.nvidia.com/tao/tao-toolkit/7.3.0/text/cv_finetuning/pytorch/object_detection/dino.html).

**Target selection:** A single camera at low FPS may fit CPU/ORT/OpenVINO;
20 streams may justify NVIDIA DeepStream for decode/batching/inference.
A static optimized TensorRT engine depends on target GPU/driver/runtime
and input shapes; treat conversion as new model release. Triton central
serving can batch concurrent requests, but network loss/staleness can be
unacceptable for inline inspection. Validate local fallback, monitor
frame/part association, and separate PLC safety logic. Tradeoff:

| Option | Use if | Validate |
|---|---|---|
| Existing smart camera / vendor CV | stable task and quick validation | calibration, error, vendor support and output contract |
| CPU OpenCV or model | small workload | p95 end-to-end cycle, memory/power |
| Edge GPU | high resolution / streaming | worst case queue, thermal throttling, numeric parity |
| Central GPU | flexible multi-site batch/async | data privacy, network SLO, batching and cost |
| VLM | technician interpretation | citations, abstention and no pass/fail certification |

Check all applicable data/model/software license terms and security
requirements with the enterprise before adoption. No GPU hardware,
external checkpoint, paid account, ROS2 or streaming service was used
in this batch. Full deployment and monitoring acceptance lives in
Volumes 10–12 and the capstones.
