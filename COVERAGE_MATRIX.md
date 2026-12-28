# Coverage matrix and evidence ledger

Read statuses literally: **executed** means someone ran the example; **documented** means written guidance exists; **reference** means an optional recipe only; **planned** has no implemented runnable example. Previous V1 local measurements are reported in `reports/local-run.txt`, with no claim they have been reproduced on a second computer.

| Business or technical thread | Existing or new entry | Evidence level | Remaining gaps |
|---|---|---|---|
| Hypothesis tests, control charts, capability | `chapters/01-statistics/` and `labs/industrial_statistics.py` | Locally executed with tests | Real measurement system and factory datasets |
| Gauge R&R, experiment design | `labs/industrial_statistics.py` and `chapters/01-statistics/` | Balanced crossed ANOVA R&R, blocked factorial and tests executed | Unbalanced mixed-effects study, representative gauge data |
| Reliability, Weibull and censored observations | Volume 01 | Right-censored Weibull maximum likelihood and tests executed | Representative fleet survival, competing risks |
| Six tabular ML applications | `labs/structured.py` | Six independent projects plus shared comparison executed | Real datasets; full service/registry, event-level maintenance metrics |
| Bayesian defect rates, energy regression | [Advanced statistics](chapters/01-statistics/advanced-labs.md) | Executed synthetic posterior and holdout regression | Time-varying/hierarchical rates, causal energy evaluation |
| Model calibration, tuning and batch inference | [Volume 02 projects](projects/structured_ml/README.md) | Three calibration examples, supplier inner tuning, warranty conformal interval, pump TreeSHAP, scrap native artifact round trip executed | Pump calibration, wider SHAP/tuning, production runtime benchmarking |
| FFT, filters, wavelets, order tracking and physics | [Volume 03](projects/signal_iot/README.md) | Executed spectrum/classification, causal filters, hydraulic residual and Kalman | Real sensors, RPM/anti-alias/hardware validation |
| IoT stream contracts | [Volume 03 event-time simulator](projects/signal_iot/event_windows.py) | Executed single partition, late/duplicate/invalid events | Kafka/Flink integration, CAN/J1939 DBC, durable checkpoint/replay |
| LSTM/GRU/1D CNN/TCN/Keras | [Volume 04 fleet benchmark](projects/sequence_models/README.md) | Executed CPU models against summary ML, purged asset/time/horizon folds | Real fleet, calibration, event-level policy, deployment |
| PCA, Isolation Forest, dense/sequence AE | [Volume 04 anomaly lab](projects/sequence_models/anomaly.py) | Healthy-only fit, validation threshold and noise-shift holdout executed | Field noise regimes, VAE/PINN and RUL extensions |
| OpenCV, TorchVision, U-Net | [Volume 05](projects/industrial_vision/README.md) | Synthetic camera calibration, classical CV, MobileNet, masks and box matching executed | Real parts, optics calibration, pretrained and runtime models |
| Croston/SBA/TSB, SES, Holt-Winters, SARIMA, global XGBoost | [Volume 06](projects/forecasting/README.md) | Executed rolling validation and test, segment choice, fallback accounting, bottom-up points | Real ERP, cold-start and demand censoring |
| Forecast uncertainty and inventory | [Volume 06 paths and policy](projects/forecasting/README.md#6-uncertainty-and-lead-time-demand) | Executed joint-path quantiles, CRPS, coverage, pinball, validation-selected policy and conservation tests | Calibration, variable lead, multi-echelon, capital/capacity constraints |
| MILP | `labs/optimization.py` | Existing unit checks | Inventory optimization and CP-SAT |
| YOLO, RT-DETR, MMDetection | [Vision framework recipes](projects/industrial_vision/framework-recipes.md) | Synthetic YOLO/COCO data export executed; framework training reference | Actual loader, training, mAP, export/inference integration |
| PatchCore, EfficientAD, Anomalib | [Vision anomaly concepts](projects/industrial_vision/anomaly.py), [recipes](projects/industrial_vision/framework-recipes.md) | Small normal patch-memory and teacher/student analogues executed, not full architectures | Actual Anomalib models, real normal/defect benchmark, hardware |
| DeepAR, N-HiTS, TFT, Darts, StatsForecast, Prophet | [Actual optional framework benchmark](projects/forecasting/library_benchmarks.py) | Six commands executed CPU, same-row baseline, small neural budgets, TFT unknown-target invariant | Larger panel, inner tuning, probabilistic hierarchy and real deployment |
| NVIDIA TAO, ROS 2, TensorRT, DeepStream | `examples/optional-recipes.md` | Reference guidance | Hardware/SDK integration tests |
| ONNX, ORT, OpenVINO, Triton, LiteRT, KServe | Chapter 11 and optional recipes | High-level reference | Verified serving endpoints and deployment contracts |
| RAG, VLMs and agents | Chapter 08 | Initial documentation | RBAC, citation quality, tool-safety tests |
| Business ROI, build/buy/partner, mentorship | `docs/decision-playbook.md`, Volume 13 | Reference | Worked financial models and communication scripts |
| Seven vertical capstones | `ROADMAP.md` | Planned | Complete integrated applications |

**Evidence policy:** Never mark a tool "tested" solely because a code snippet was written, an import succeeded, or a hypothetical benchmark was described. Local tests verify small algorithms and invariants; they do not establish industrial field safety, model calibration or actual ROI.

See [Volumes 01–02 validation](reports/volume-01-02-validation.md) for actual metrics and reproducible commands.

See [Volumes 03–05 validation](reports/volume-03-05-validation.md) for executed comparisons and limitations.

See [Volume 06 validation](reports/volume-06-validation.md) for local results, uncertainty and inventory limitations.
