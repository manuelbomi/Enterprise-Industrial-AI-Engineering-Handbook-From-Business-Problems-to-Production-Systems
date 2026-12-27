# Volume 05 — Industrial computer vision: from pixels to inspection

A quality engineer asks whether a camera can detect scratches, verify a
connector, or measure a machined dimension. These are not the same tasks.
Start with optics, fixture, cycle time, defect definition and cost of wrong
disposition, not with a neural architecture. A camera cannot certify
subsurface weld integrity; use approved NDT such as ultrasonic or
radiographic inspection when required. Models support, never replace,
approved acceptance standards and independent machine safety.

![Inspection workflow](architecture.svg)

## Run the locally validated labs

~~~bash
# Use an isolated venv. Install matched CPU torch and torchvision builds.
python -m pip install -r requirements-vision-labs.txt
python -m projects.industrial_vision.geometry
python -m projects.industrial_vision.segmentation
python -m projects.industrial_vision.classification
python -m projects.industrial_vision.anomaly
python -m projects.industrial_vision.dataset_export --output outputs/surface-demo
python -m pytest -q tests/test_vision_projects.py
~~~

The exporter requires a new output directory and writes original synthetic
PNG images and annotations only. No model weights or data downloaded.
See [actual benchmark report](../../reports/volume-03-05-validation.md).
[Specialist framework deployment recipes](framework-recipes.md) cover
Ultralytics YOLO/RT-DETR, MMDetection, Anomalib and NVIDIA TAO; they
are **optional references, not locally tested integrations**.

## 1. Choose the correct problem

| Need | Output | Baseline | Alternatives |
|---|---|---|---|
| Is this part good/defective? | image-level label/risk | local intensity+logistic | MobileNet, ResNet, ViT |
| Are bolts/connectors present? | boxes + class + score | fixture ROIs/template match | YOLO, RT-DETR, Faster R-CNN |
| Where is the scratch or paint defect? | per-pixel mask | threshold/geometry | U-Net, DeepLab, Mask R-CNN |
| How wide is the opening? | dimension + uncertainty | calibrated contours/homography | telecentric/3D metrology |
| Is there a previously unseen anomaly? | heatmap + review score | normal patch statistics | PatchCore, EfficientAD, Anomalib |
| Explain a service photo | grounded description | manual/SOP search | vision-language model with review |

Classification cannot tell exactly where an issue is; detection boxes cannot
provide accurate defect area; segmentation is not a physical dimension
without calibration. A VLM is useful for technician knowledge tasks but is
not a validated production defect detector or metrology system.

## 2. Optics, calibration and dimension

Pixels are not millimeters. With camera pinhole projection, homogeneous
image coordinate u~K[R|t]X, K is the intrinsic matrix (focal lengths and
principal point in pixels), R a rotation, t translation and X a point in
world units. For a point at depth Z=500 mm, horizontal offset X=50 mm,
f_x=800 px and center c_x=320 px, u=f_x X/Z+c_x=400 px in the ideal
undistorted case. Radial distortion can shift positions; calibrate lens
and verify pose.

[geometry.py](geometry.py) uses OpenCV to:
1. Create four reference correspondences on the same plane. Fit a 3×3
   homography H so homogeneous world-plane position x~H u. Recover a
   50 mm span in a perspective projection; raw pixel distance is not mm.
2. Measure a synthetic circle using a known orthographic scale 5 px/mm.
   Radius 40 px implies diameter 2×40/5=16 mm.
3. Project a verified virtual checkerboard of 7×5 points with 20 mm pitch
   into 14 camera poses using known focal lengths and mild lens distortion.
   Estimate intrinsics on 12 views and solve extrinsics on two held-out
   poses. Compute RMS reprojection error = sqrt(mean(||u_obs-u_pred||²)),
   in pixels. This evaluates solver consistency, not detector accuracy
   or full-gauge uncertainty. Real calibration requires detected subpixel
   corners, lens/focus/temp stability, independently traceable artifacts
   and repeated measurement R&R.

Select field of view, sensor resolution and lighting based on smallest
defect. A 100 mm field at 1000 px means nominal .1 mm/px; a .2 mm scratch
spans about two pixels before blur. Verify optics, motion blur and
distortion. A 50 µs exposure is only illustrative; at 1 m/s, motion is
.05 mm. Do not choose thresholds without gauge uncertainty and engineering
specifications. Homography is valid only on the reference plane.
For 3D shapes, shiny surfaces, occlusion or depth variation, consider
telecentric optics, stereo, structured light, laser triangulation and
traceable metrology if justified. Check vendor systems against your
measurement repeatability and required cycle time.

## 3. Synthetic industrial visual dataset and baselines

[data.py](data.py) generates 64×64 single-channel surfaces with four known
fixture-like rivets, gradients, noise, dark/bright scratches and blemishes.
A binary mask gives exact synthetic pixels. Images in independent simulated
batches differ in illumination; they are not augmented copies of the same
part. Use 300 training, 90 validation and 120 later held-out images. For
segmentation/classification, the independently seeded final test cohort
uses seed 2026 after an initial exploratory run suggested robust brightness
centering and fixture-aware baseline. Train/validation seed=42 remain
fixed. Real datasets should split by physical part, production lot, camera,
date and product family; never split video adjacent frames across folds.
Systematic fixture position is a strong assumption, so missing/misplaced
rivets must have a separate assembly check.

**Classical CV:** median filter estimates local background, score is
absolute intensity residual (normalized 0–1). The fixture-aware baseline
ignores the four known rivet regions, a deliberate assumption that
requires aligned fixtures and separate checks of masked areas. Threshold
is selected on validation only. Otsu, adaptive thresholding, morphology,
contours and template matching are good alternatives. Reflective surfaces
may need polarized lighting before more complex ML.

**Image classification:** [classification.py](classification.py) compares
logistic on three visual summary features with TorchVision MobileNetV3-small
trained from scratch (weights=None) on the same folds. MobileNet uses
efficient convolutions; 6 epochs, BCE from logits and validation AP
checkpoint. RGB conversion repeats the grayscale channel; real approved
pretrained models require their associated transforms. Score AP,
ROC-AUC, raw Brier and precision/recall from a validation threshold.
For assumed $8 inspection, $100 avoidable loss and .5 efficacy,
break-even risk=.16; a .3 calibrated probability gives .3×50−8=$7
expected net. Price of extra review includes cycle time and false holds.
True savings require a validated pilot.

![Original generated surface, mask and residual](surface-example.svg)

*Generated validation sample (not a reported model benchmark). Recreate with the [visualization utility](visual_examples.py).*

## 4. Detection and segmentation

A bounding box uses x_min,y_min,x_max,y_max in pixels. IoU =
intersection area / union area. Boxes of area 100 px² each with intersection
60 px² give IoU=60/(100+100−60)=.429. AP integrates precision–recall over
confidence thresholds for a class; mAP averages appropriate classes and
IoU thresholds (COCO convention uses several thresholds). The local
TorchVision example converts masks to component boxes with OpenCV, applies
NMS (non-max suppression) and matches one-to-one at IoU>=.5, reporting
box precision/recall. It does **not** report COCO mAP. Real YOLO predicts
candidate boxes/classes and confidence, often uses NMS depending on
architecture; RT-DETR predicts a set using learned object queries,
attention and bipartite assignment (typical DETR design avoids NMS).
For dense or tiny defects, compare input resolution, tiling, overlap
merging and physical mm/px. See framework recipes for actual dataset
construction/training/export references.

**U-Net** in [segmentation.py](segmentation.py) has two encoder scales,
a bottleneck, transpose-convolution decoder and skip connections. Skip
connections preserve local geometry; lower scales learn context. Tensor
[N,1,64,64] → [N,8,64,64] → [N,16,32,32] → [N,24,16,16] →
upsampling with concatenated skip features → [N,1,64,64] logits.
Output probability-like pixel scores are not automatically calibrated.
Normalize brightness per image using its own median. With small defect
area, class-weighted BCE plus soft Dice loss discourages predicting
all background. The Dice metric = 2|prediction ∩ target|/(|prediction|
+|target|); if predicted area 80 and true area 100, overlap 60, Dice=.667,
IoU=.5. Both mask metrics evaluate pixels, while a quality team may need
missed-parts and false-hold rates. Never conceal missed critical defects
in pixel-average metrics. Use validation Dice to choose checkpoint and
pixel threshold. Held-out image alarms require >=6 detected pixels,
an illustrative review policy not a spec. Guard against class imbalance,
tiny critical defects and data leakage.

A 2D CNN filter learns spatial weights across neighboring pixels;
e.g. a 3×3 kernel detects local edge patterns. For precise complex
instances, Mask R-CNN (two-stage region/box and mask prediction) or
MMDetection ecosystem can be appropriate. For fast high-resolution
edge inspection, compare compact detector/segmentation architectures,
optimized runtime and classical alternatives.

## 5. Healthy-only visual anomaly detection

When defective examples are rare, use known-good images to establish a
normal reference. [anomaly.py](anomaly.py) implements two **educational**
analogues, not full published architectures.

- Normal patch memory: tile 64×64 image into 8×8 patches, four descriptors
  (mean, SD, average absolute horizontal/vertical gradient). Fit descriptor
  normalization on healthy train only, store deterministic subset and
  nearest neighbor distance d(q,M)=min_m ||q−m||₂. For q=(1,2) and memory
  m=(1,1), distance 1 in normalized units. Upsample patch heatmap. Actual
  PatchCore uses pretrained intermediate CNN representations and
  representative coreset selection, with richer scoring.
- Local teacher/student: fixed random convolutional teacher, student
  trained to match feature maps only on normal images. At coordinate
  (x,y), score=mean_channel((teacher−student)²). E.g. differences .2,.1
  produce .025. Actual EfficientAD is a separate model including trained
  feature extraction, student/teacher and global autoencoder-based
  components; the tiny local network is not its benchmark.
- Aggregate image score as average largest 1% pixel values, choose
  95th percentile of **normal validation** image scores. Report image AP,
  pixel AP, FPR and recall. Lighting and camera change can drive FPR well
  above target; stabilize optics and acquire representative healthy
  conditions before deployment. Anomaly scores are dimensionless, not
  calibrated probability or automatic pass/fail. Full Anomalib recipe,
  MVTec AD/LOCO/VisA adaptation and hardware validation remain future.
  Review dataset and model terms before use.

## 6. Dataset adapters for specialist frameworks

[dataset_export.py](dataset_export.py) writes images/train,val,test,
labels/train,val,test and dataset.yaml for YOLO-format detection;
class 0 and normalized center x,y,width,height. Example box x=10,y=20,
width=8,height=4 in 64×64 gives center=(14/64,22/64), size=(8/64,4/64).
Also writes separate COCO annotation JSONs with absolute xywh, category
ID 1, area and column-major mask run-length encoding for instance
segmentation consumers. Empty images get empty annotation files.
Tests verify count, bounds, RLE area, no overwrite and shape.
The adapter was executed, but integration with individual vendor
loaders/training stacks has not been run. See [detailed recipes](framework-recipes.md).

## 7. System design and deployment

1. Optics: lighting, trigger, camera hardware, geometric calibration,
   known part ID, encoder/timestamp, image quality/blur/exposure check.
2. Inference: deterministic ROI preprocessing, model bundle (schema,
   calibration, threshold, model version) in shadow mode.
3. Human inspection: show overlay/box/mask, uncertainty, part and camera ID,
   confidence, explanation of unsupported inputs; approved independent
   PLC safety and rejection mechanisms. No ML-controlled safety.
4. Feedback: record verified inspection, defect type, disposition,
   rework/scrap expense; authorized MES write via adapters, never raw
   credentials in source.
5. Monitor p50/p95/p99 image-to-review latency, dropped frames,
   memory/temperature, camera movement, brightness, model/version,
   false rejects and critical misses by defect family. Stale or bad image
   must revert to approved manual inspection or independent process rule.
6. Edge NVIDIA GPU/Jetson with TensorRT, Intel CPU/iGPU with OpenVINO,
   ONNX Runtime on general CPU, or DeepStream for multiple video streams
   and Triton when shared serving justifies networking. Benchmark actual
   target using batch, resolution, pre/post latency and numeric parity.
   No converted runtime or appliance benchmark claimed here.

Hypothetical quality pilot: 500,000 parts/year, 2% defects, model-assisted
inspection prevents 25% of avoidable $150 defect loss, gross opportunity
=500000×.02×.25×150=$375,000. If annualized costs $120,000, net scenario
$255,000, before additional throughput, false-hold and validation costs.
Prevention is a pilot assumption, not equivalent to image recall or IoU.
Compare traditional optics/vision vendor vs in-house or managed service
for installation, validation, maintenance, license, calibration and uptime.

## 8. Troubleshooting and exercises

| Symptom | Check | Action |
|---|---|---|
| False rejects after illumination change | exposure, white balance, contamination | verify reference image; recalibrate |
| Dimension error off-plane | depth and optics | use telecentric/3D equipment |
| Excellent image AP, poor localization | box/pixel ground truth | choose localization task and evaluate |
| Novel defect missed | training coverage, anomaly reconstruction | independent holdout and inspection |
| Model slow | resize, batch, memory copy, pre/post | profile end-to-end before optimizing |
| Missing/misplaced fixture | alignment and assembly checks | no geometry-masked pass |

Exercises:
1. At 0.1 mm/px, a four-pixel feature nominally spans .4 mm only if
   calibrated and planar; pixel uncertainty matters.
2. For predicted/truth overlap 60 of 80 and 100 pixels, IoU=.5, Dice=.667.
3. Masking rivets may hide a real defect there; add a separate validated
   inspection of those locations. Change the fixture positions to stress-test.
4. A 1% FPR on 10,000 healthy parts means ~100 false review requests/day.
5. Explain why the synthetic classical baseline can outperform a neural
   network on a stable fixture, yet fail on rotated, variable products.
6. Compare full PatchCore with the tiny patch-memory method using same
   train/validation/test cohorts only after installing and validating
   compatible framework dependencies. Never compare reported public
   benchmarks on different datasets as if they were equivalent.

References: [OpenCV calibration](https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html),
[TorchVision](https://pytorch.org/vision/stable/index.html),
[PatchCore paper](https://arxiv.org/abs/2106.08265),
[EfficientAD paper](https://arxiv.org/abs/2303.14535),
[Anomalib](https://anomalib.readthedocs.io/en/latest/).
