# Industrial computer vision

Choose the visual output you actually need.


**Expanded engineering labs:** [Volume 05 learning guide](../../projects/industrial_vision/README.md) — camera calibration, classical CV, TorchVision classification/localization, U-Net, normal-only visual anomalies and YOLO/COCO data adapters. Each guide includes data contracts, math, annotated implementation, independent evaluation, alternatives, deployment, ROI and exercises. [Measured local evidence](../../reports/volume-03-05-validation.md).

## What you will learn

OpenCV, TorchVision, YOLO, RT-DETR, U-Net, MMDetection, Mask R-CNN, PatchCore, EfficientAD, Anomalib, NVIDIA TAO, camera calibration.

## When to use it

OpenCV for calibrated geometry; classification for whole image; detection for boxes; segmentation for masks; PatchCore for normal patch distance; EfficientAD for teacher-student and global anomaly detection. RGB cannot certify subsurface weld integrity.

## Industrial example

Assembly verification, paint and weld inspection, dimensional measurement, novel surface defects.

## Try it

`python -m labs.vision`

## Architecture

![Reference architecture](../../images/05-vision.svg)

[Specialist vision framework recipes](../../projects/industrial_vision/framework-recipes.md) are explicitly unexecuted third-party integrations; see evidence ledger.

## Before production

Define the decision owner, input contract, independent evaluation set, baseline, latency budget, business KPI and rollback plan. Document failure modes and what happens when data or inference is unavailable.

[Return to handbook](../../README.md)
