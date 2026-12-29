# Technology selection — choose the least complex method that works

Start with a baseline the decision owner understands. Match evaluation to the business decision rather than chasing the most impressive model. The following is a reference to the deeper mathematical explanations and executable examples.

| Problem | Baseline | Candidate / reason | Benchmark and trap |
|---|---|---|---|
| Excess scrap | SPC, measurement-system analysis | XGBoost for structured drivers; U-Net for pixel-level defects; DOE for causal interventions | Cost per good part, false rejects and escaped defects; correlation is not causality |
| Pump failure | Threshold + FFT/RMS, Weibull | XGBoost for window features; LSTM/GRU/TCN/1D CNN for sequences; healthy-only AE if rare labels | Event recall, alert burden, lead time, cost; overlapping windows leak |
| Warranty cost | Mean by product/age | CatBoost for categories, censored reliability/survival models | MAE, intervals, cost by cohort; incomplete claims |
| Supplier delays | Historical late rate | Random forest/logistic, survival analysis, stochastic sourcing | Calibration and expedite cost; supplier time splits |
| Resale valuation | Median by age/hours | LightGBM, quantile regression | MAE and uncertainty; market and fleet drift |
| Customer purchase | Historical rate | Logistic/boosting; randomized uplift model for treatment effect | Incremental conversions, calibration; propensity alone is not uplift |
| Excess inventory | Order-up-to, Croston/SBA/TSB, exponential smoothing | Global DeepAR/N-HiTS/TFT on suitably rich history; scenarios + MILP | Service and holding costs; stockout censoring |
| Throughput | Little's law, bottleneck analysis | Discrete-event simulation, CP-SAT/MILP | Wait, schedule feasibility, margin; optimizing wrong constraint |
| Inconsistent visual quality | OpenCV geometry and SPC | YOLO/RT-DETR boxes; U-Net masks; PatchCore/EfficientAD anomaly | Per-defect recall, false reject, calibrated dimensions; optics first |
| Energy | Degree-day or load regression | Physics-informed ML, MPC in controlled settings | kWh per comparable output, constraints; confounding |
| Warehouse congestion | Queueing and simulation | Routing, ROS 2, sensor fusion and constrained planning | Throughput, route conflict and protective independence |
| Knowledge access | Keyed SQL, keyword search | RAG/LLM/VLM when semantic or visual reasoning adds value | Grounded accuracy, abstention, ACL and cost; hallucination |
| Inference cost | Measure baseline CPU | ONNX, OpenVINO, TensorRT, LiteRT, quantization, distillation, routing | p95/p99, memory, decision parity; target device |
| Deployment reliability | Versioned baseline and manual approval | MLflow, KServe/Triton, monitoring, canary, rollback | Availability, label coverage, revocation; no blind rollback |
| AI investment | Transparent cash flow | ROI, NPV, TCO, sensitivity and constrained portfolio | Counterfactual and adoption; reject double counting |

See [discipline index](../../DISCIPLINE_INDEX.md) for full framework inventory and [expanded volumes](../../EXPANDED_VOLUMES.md) for implementation. Algorithms that solve different output types are complementary: a detector produces a box, a forecast produces a future distribution, an optimizer produces a constrained decision, and an LLM generates language. Do not ask one to impersonate all four.

## Selection workshop

1. State the action and cost of false acceptance, false rejection and abstention.
2. Define available inputs at decision time and independent validation cohort.
3. Compare rules/statistical model with a learned model; choose complexity only when measured incremental value or operational constraints justify it.
4. Define an appropriate uncertainty measure and human fallback.
5. Document a vendor alternative with equivalent test data and hard gates.
6. Choose serving based on latency, data residence, memory, connectivity and lifecycle support—not model fashion.
