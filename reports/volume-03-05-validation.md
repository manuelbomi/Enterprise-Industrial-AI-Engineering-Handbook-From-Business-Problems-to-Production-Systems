# Volumes 03–05: local execution evidence

**Run date: 2026-12-27**. Synthetic data only; CPU Intel Xeon Platinum 8573C, 9 visible CPUs, numerical/model threads capped at 2, Python 3.12.16. NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, scikit-learn 1.8.0, XGBoost 3.5.0, PyWavelets 1.10.0, PyTorch 2.16.0+cpu, TorchVision 0.29.2+cpu, TensorFlow CPU 2.22.1 / Keras 3.16.0 (separate Python environment), OpenCV 5.1.0.95 wheel, pytest 9.2.0. Versions record actual environment, not an enterprise compatibility guarantee. No GPU, paid services, downloaded model weights or GitHub Actions.

38 tests passed, one unrelated anyio pytest plugin deprecation warning. One initial sequence-normalization invariant test failed due to float32 accumulation accuracy; fixed accumulation to float64 and re-ran both frameworks plus suite. This is evidence of regression tests and actual execution, not validation of field readiness.

## Reproduce

Install root requirements and optional sequence/vision/TensorFlow requirements in suitable environments. Run from root (TensorFlow in separate environment):

~~~bash
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2
python -m projects.signal_iot.spectral
python -m projects.signal_iot.physics
python -m projects.signal_iot.event_windows
python -m projects.sequence_models.benchmark
python -m projects.sequence_models.anomaly
python -m projects.sequence_models.keras_lstm
python -m projects.industrial_vision.geometry
python -m projects.industrial_vision.segmentation
python -m projects.industrial_vision.classification
python -m projects.industrial_vision.anomaly
python -m projects.industrial_vision.dataset_export --output outputs/surface-demo
python -m projects.industrial_vision.visual_examples --output outputs/figures
python -m pytest -q
~~~

Model fit seconds are CPU training/checkpoint-selection time, not production p95 latency; concurrent experiments may affect timings. Model scores are raw, not calibrated probabilities. Use actual events, representative sample size, latency and cost measurements before making deployment decisions.

## 03 — industrial signals and event time

60 assets × 20 simulated condition windows (1024 samples, 2048 Hz); only 360/60/60 train/validation/test rows after isolating asset and time cohorts. Test prevalence 33.3%. Seed 42; current condition, not future failure. Validation threshold uses illustrative inspection cost only.

| Model | AP | ROC-AUC | Brier | Precision | Recall | Fit s |
|---|---:|---:|---:|---:|---:|---:|
| RMS_logistic | 0.529 | 0.679 | 0.218 | 0.345 | 1.000 | 0.003 |
| spectral_logistic | 0.770 | 0.787 | 0.213 | 0.484 | 0.750 | 0.003 |
| spectral_forest | 0.656 | 0.709 | 0.370 | 0.373 | 0.950 | 0.162 |

Known order 3 was recovered as 3.0008 during simulated RPM ramp. Spectral logistic had highest AP on this small cohort; forest raw scores had worse Brier. Physics lab: 200 bar × 60 L/min = 20.0 kW; apparent efficiency 0.80. Scalar Kalman pressure MAE 2.131 → 0.922 bar on the artificial signal. Event-time example emitted 1 finalized window (2 unique readings; RMS 3.536 m/s²), counted one duplicate, one invalid event and one late event.

Raw results: [spectral](volume-03-05/spectral.json), [physics](volume-03-05/physics.json), [event windows](volume-03-05/event_windows.json).

## 04 — sequence failure prediction (same fleet, same folds)

120 assets × 180 days, four channels, seed 42. 24-day windows predict event in following five days; 1,714 / 275 / 276 / 216 rows (train/tune/policy/test), test prevalence 10.65%, asset-disjoint chronological windows with nonoverlapping future label ranges. No event-day prediction. Scaler fit on training only. Raw Brier, AP and precision/recall under policy selected on distinct fold. Overlapping positive windows are not independent failures.

| Model | AP | ROC-AUC | Raw Brier | Precision | Recall | Fit s |
|---|---:|---:|---:|---:|---:|---:|
| training_prior | 0.106 | 0.500 | 0.096 | 0.106 | 1.000 | 0.00 |
| summary_logistic | 0.217 | 0.696 | 0.092 | 0.179 | 0.304 | 0.01 |
| summary_XGBoost | 0.151 | 0.587 | 0.099 | 0.112 | 0.957 | 0.07 |
| LSTM | 0.166 | 0.616 | 0.093 | 0.189 | 0.739 | 2.53 |
| GRU | 0.250 | 0.601 | 0.096 | 0.114 | 0.348 | 1.53 |
| 1D_CNN | 0.255 | 0.699 | 0.093 | 0.107 | 0.783 | 0.72 |
| TCN | 0.192 | 0.683 | 0.092 | 0.173 | 0.783 | 1.62 |
| Keras_LSTM | 0.171 | 0.645 | 0.093 | 0.186 | 0.696 | 3.10 |

1D CNN slightly leads AP in this synthetic holdout; the summary logistic baseline remains competitive and simpler. Only 23 positive test windows, which may refer to fewer actual events. Thresholds and row-level scenario values must not be interpreted as realized economics. Separate calibration, event-level recall/cooldown and cross-site validation remain necessary. PyTorch/Keras differences also reflect initialization and model training choices; no broad framework-speed finding.

Raw results: [PyTorch + baseline](volume-03-05/sequence.json), [Keras](volume-03-05/keras.json).

### Healthy-only temporal anomaly experiment

500 healthy training, 180 validation, 240 held-out windows (32 samples × 3 normalized simulated channels), independent artificial assets, increasing noise, seed 42. Test fault prevalence 30.8%. Threshold 95th percentile of healthy validation scores. Score indicates deviation, not event probability.

| Model | AP | ROC-AUC | Test FPR | Test fault recall |
|---|---:|---:|---:|---:|
| PCA | 1.000 | 1.000 | 0.404 | 1.000 |
| IsolationForest | 0.683 | 0.813 | 0.078 | 0.446 |
| dense_AE | 0.998 | 0.999 | 0.398 | 1.000 |
| LSTM_AE | 0.981 | 0.989 | 0.120 | 0.973 |

Important: PCA/dense AE rank synthetic anomalies almost perfectly, yet false alarms reach ~40% after the noise shift. Do not treat rank performance as robust threshold calibration. The LSTM AE trades somewhat lower ranking for fewer false alarms in this example. See [raw scores report](volume-03-05/anomaly.json).

## 05 — vision: geometry, image screening, localization and anomalies

OpenCV calibration with 12 training and 2 held-out projected checkerboard views: training reprojection RMS 0.161 px; held-out pose reprojection RMS 0.153 px. Synthetic 50 mm planar span measured 50.0 mm; circle diameter 16.00004 mm vs 16 mm design. No real optics, gauge R&R or precision certification. [Raw geometry results](volume-03-05/geometry.json).

### Segmentation and component detection

300/90/120 independent artificial images, 64×64 gray surface; test seed 2026 after exploratory development led to brightness normalization and fixture masking, train/validation seed 42. Test defect prevalence 38.3%. Validation selects threshold and U-Net checkpoint. Image alarms require >=6 predicted pixels. Masks matched via TorchVision boxes at IoU>=.5, not COCO mAP.

| Model | Dice | Mask IoU | Box precision | Box recall | Image recall | Healthy FPR |
|---|---:|---:|---:|---:|---:|---:|
| intensity_residual | 0.241 | 0.137 | 0.088 | 1.000 | 1.000 | 1.000 |
| fixture_residual | 0.948 | 0.901 | 0.938 | 0.978 | 1.000 | 0.000 |
| tiny_UNet | 0.928 | 0.865 | 0.932 | 0.891 | 0.957 | 0.000 |

Known fixture geometry made the classical method strong. It would miss defects in masked fixture regions or fail out of alignment; a separate validated check is required. The tiny U-Net is viable on synthetic defects, but is not automatically the best choice. [Raw segmentation results](volume-03-05/segmentation.json).

### Whole-image screening

Same final held-out cohort; TorchVision MobileNetV3-small initialized from scratch (no pretrained model). Compare a logistic model on fixture-aware visual summary features; threshold selected on validation only; raw Brier reported.

| Model | AP | ROC-AUC | Raw Brier | Recall | Healthy FPR |
|---|---:|---:|---:|---:|---:|
| visual_features_logistic | 1.000 | 1.000 | 0.004 | 1.000 | 0.000 |
| MobileNetV3_small_scratch | 0.495 | 0.542 | 0.382 | 1.000 | 1.000 |

The visual-feature model separates this deliberately simple generated task; MobileNet trained from scratch on few artificial images does not. This is not proof of field perfection or of a general weakness of MobileNet. Transfer learning, optics robustness, and representative manufacturing defects are follow-ups. [Raw classification](volume-03-05/classification.json).

### Normal-only visual anomaly concepts

180 normal-only training images, 90 threshold-validation, 120 test; seed 42, lighting shift, test prevalence 50.8%. Image score mean of largest 1% pixel heatmap values. Threshold 95th percentile of healthy validation. Local memory and teacher-student are **analogues**, not full PatchCore/EfficientAD.

| Model | Image AP | Image ROC-AUC | Pixel AP | Test FPR | Test recall |
|---|---:|---:|---:|---:|---:|
| normal_patch_memory | 0.813 | 0.795 | 0.175 | 0.339 | 0.705 |
| local_teacher_student | 0.673 | 0.563 | 0.119 | 0.271 | 0.393 |

Normal patch memory uses 3840 stored descriptors. Both methods exhibit elevated false alarms under lighting shift. Calibrate optics and collect representative healthy conditions before further model selection. [Raw anomaly results](volume-03-05/vision_anomaly.json).

The [dataset export](volume-03-05/dataset_export.json) generated 510 original images with YOLO labels and COCO box/mask RLE data; format invariants passed. Generated images and model artifacts were not committed. Visual diagnostic SVGs were rendered locally from the synthetic sources.

## Remaining work and evidence boundary

- Real signals and visual datasets, approved sensor/camera calibration, event-level maintenance outcomes, grouped confidence intervals and field trials.
- Actual broker/stream cluster and CAN/J1939 gateway integration, persistent state/replay/idempotent sink, verified production feature contract.
- Probability calibration for sequences; more complete survival/RUL, VAE/PINN models, robust anomaly thresholds and field drift.
- Full YOLO/RT-DETR, MMDetection, Anomalib PatchCore/EfficientAD and TAO training/inference integrations not run; optional recipes and local synthetic format adapter are provided. GPUs, ONNX/TensorRT/LiteRT runtime conversion and MES integration are not tested.
- No model weights, industrial credentials, private data, realized ROI or production deployment claims. No active Actions workflow files.
