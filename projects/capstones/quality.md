# Capstone 2 — Intelligent manufacturing quality

**Decision:** Should a suspect component receive qualified human inspection? A missed defect may escape downstream; unnecessary rejects create rework/scrap. Keep approved inspection in both arms. The demonstration uses a constant-prior baseline, classical vision + tabular logistic classifier, and PyTorch CNN with a sensor feature.

![Quality data and decision architecture](diagrams/quality.svg)

## Executed system

Run python -m projects.capstones.quality. [Source](quality.py) makes 320 training, 100 validation, 160 holdout independent 32×32 grayscale images (seeds 1411–1413). Artificial darker defects and healthy nuisance scratches are sampled; normalized process temperature is correlated with probability, not a label. Holdout lighting changes by -18 intensity units. Schema expects uint8 image with known shape and finite sensor. OpenCV Gaussian smoothing, residual percentile/max and variance plus sensor become logistic inputs. Tiny CNN uses two convolutions, adaptive max pooling and concatenated temperature. Per-image centering uses acquired pixels. Optimize binary cross-entropy on train, freeze cost-based threshold and choose policy on validation. Holdout outputs populate human quality-review queue, not reject instructions.

Convolution applies learned weighted sums over neighborhoods; receptive fields capture texture. Classification reports likelihood, not location; U-Net for pixel masks, RT-DETR/YOLO for boxes, PatchCore/EfficientAD for novel anomalies with normal examples, OpenCV geometry for dimensions with calibrated optics. Real inspection requires surface reflectivity, optics, lens distortion, exposure, part revision and measurement-system analysis. Capstone uses OpenCV and CNN, not U-Net/YOLO/PatchCore; see Volume 05 for labs/optional frameworks.

## Economics and evaluation

FP/FN proxy $10 per unnecessary review and $80 per missed defect; 5 false reviews + 3 misses=$290. Actual unit loss includes scrap, rework, escape/warranty, throughput, labor and severity. Compare independent lot/product/line holdouts, precision, recall, AP, Brier, false rejects/escapes, per-product segmentation metrics/dimensional uncertainty. Qualified independent detection and actual sample size matter for severe defects.

## Deploy and operate

Approved camera trigger → bounded decode/shape/calibration → sensor time join → CPU OpenCV or ONNX/TensorRT/OpenVINO → independent inspection policy → human quality review → approved MES record. Edge suits low-latency/disconnected sites, GPU DeepStream multiple cameras with target verification. Check preprocessing parity and target error/latency. Never use raw model output as sole safe-reject or physical control. Camera disconnected, missing sensor, wrong part, corrupt frame or expired model → approved manual inspection, never declare good based on absent evidence. Local capstone validates shape/sensor; actual optics and qualified PLC path are out of scope.

Illustrative latency budget 50 ms/frame if line permits; monitor p95, drops, blur, light distribution, drift, review backlog, version and label coverage. Local training/run time is not end-to-end inference. OT segmentation and approved change process required.

## Practice

Change light shift/defect strength in copy; rerun holdout comparison. Try invalid frame/NaN. If misses rise, quarantine instead of tuning on holdout. Use Volume 05 for localization/anomaly, Volume 11 CPU export/quantization, Volume 12 release gates.

[Evidence](../../reports/volume-14-validation.md) | [Vision](../industrial_vision/README.md) | [Return](README.md).
