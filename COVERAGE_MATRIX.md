# Coverage matrix and evidence ledger

Read statuses literally: **executed** means someone ran the example; **documented** means written guidance exists; **reference** means an optional recipe only; **planned** has no implemented runnable example. Previous V1 local measurements are reported in `reports/local-run.txt`, with no claim they have been reproduced on a second computer.

| Business or technical thread | Existing or new entry | Evidence level | Remaining gaps |
|---|---|---|---|
| Hypothesis tests, control charts, capability | `chapters/01-statistics/` and `labs/industrial_statistics.py` | Expanded code; CI checks in this PR | Real measurement system and factory datasets |
| Gauge R&R, experiment design | `labs/industrial_statistics.py` and `chapters/01-statistics/` | Deterministic synthetic examples and tests | Full crossed mixed-effects R&R, blocked DOE |
| Reliability, Weibull and censored observations | Volume 01 | Explained; synthetic estimation example | Censored fleet survival, competing risks |
| Six tabular ML applications | `labs/structured.py` | Previously executed on synthetic independent rows | Expanded comparison in labs/structured_study.py; CI pending; independent temporal studies, calibration and serving remain |
| FFT and hydraulic physics | `labs/statistics_signals.py` | Existing unit check and demo | Sensor calibration, streaming windows, equipment validation |
| LSTM/CNN/autoencoders | `labs/deep_learning.py` | Prior demonstration only | Reproducible train/validation/test benchmark |
| OpenCV and U-Net | `labs/vision.py` | Demo; previous run report has limitations | Full tests and visual datasets |
| Croston/SBA/TSB and Holt-Winters | `labs/forecasting.py` | Existing local unit checks | Forecast uncertainty/rolling evaluation |
| MILP | `labs/optimization.py` | Existing unit checks | Inventory optimization and CP-SAT |
| YOLO, RT-DETR, MMDetection, TorchVision | `examples/optional-recipes.md` | Reference guidance | Pinned version and test data |
| PatchCore, EfficientAD, Anomalib | `examples/optional-recipes.md` | Reference guidance | Measured anomaly benchmark |
| DeepAR, N-HiTS, TFT, Darts | `examples/optional-recipes.md` | Reference guidance | Measured backtest and requirements |
| NVIDIA TAO, ROS 2, TensorRT, DeepStream | `examples/optional-recipes.md` | Reference guidance | Hardware/SDK integration tests |
| ONNX, ORT, OpenVINO, Triton, LiteRT, KServe | Chapter 11 and optional recipes | High-level reference | Verified serving endpoints and deployment contracts |
| RAG, VLMs and agents | Chapter 08 | Initial documentation | RBAC, citation quality, tool-safety tests |
| Business ROI, build/buy/partner, mentorship | `docs/decision-playbook.md`, Volume 13 | Reference | Worked financial models and communication scripts |
| Seven vertical capstones | `ROADMAP.md` | Planned | Complete integrated applications |

**Evidence policy:** Never mark a tool "tested" solely because a code snippet was written, an import succeeded, or a hypothetical benchmark was described. Automated CI checks verify small algorithms and invariants; they do not establish industrial field safety, model calibration or actual ROI.
