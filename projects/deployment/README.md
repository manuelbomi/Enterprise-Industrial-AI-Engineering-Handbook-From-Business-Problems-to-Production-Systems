# Volume 11 — Cloud, edge and GPU deployment

A model that performs well in a notebook has only solved half of the problem. Imagine that we are monitoring hydraulic equipment across factories. The technician needs a trustworthy risk estimate in time to schedule an inspection; a camera system needs to flag a suspicious part before it leaves the inspection station; the planning team can wait until the morning for thousands of demand predictions. All three need different serving architectures. None requires an LLM by default.

The engineer's job is to choose the **cheapest reliable architecture that meets the actual decision deadline**, not the fastest demo. Learn how to export models, check contract and numerical parity, optimize CPU/GPU execution, serve and batch requests, handle stale observations and roll back safely. Build on [Volume 05 vision](../industrial_vision/README.md), [Volume 08 language AI](../generative_ai/README.md), [Volume 09 robotics](../robotics/README.md) and [Volume 10 data engineering](../data_engineering/README.md). Volume 12 will deepen registry, monitoring and promotion.

![Edge, cloud and serving architecture](architecture.svg)

## 1. Start with a business problem

| Decision and owner | Deadline / data | First choice | When to upgrade | Failure disposition |
|---|---|---|---|---|
| Maintenance planner prioritizes hydraulic inspections | Seconds to minutes; small tabular sensor rows | Rules + logistic/XGBoost CPU service or scheduled batch | LSTM/1D CNN when temporal holdout improves lead time; ONNX/ORT for portability | Mark unavailable; technician uses normal maintenance process |
| Quality engineer reviews surface defects | Camera frame before station deadline | Controlled lighting + OpenCV rule; edge camera runtime | YOLO, RT-DETR, U-Net, PatchCore; GPU/TensorRT only if required | Quarantine/manual inspection; independent PLC/safety function |
| Inventory planner approves restock | Overnight ERP; large tabular panel | Partitioned CPU batch forecasting | GPU TFT/DeepAR if materially better; MILP after forecasts | Never publish partial plans as complete |
| Fleet manager prioritizes warranty cases | Daily or interactive; structured records | CatBoost/LightGBM in CPU batch or API | Shared managed endpoint when justified | Escalate, no automatic denial |
| Technician retrieves service knowledge | Seconds; private versioned documents | Search/citation/RAG, small embedding model on CPU | GPU LLM or managed private endpoint for complex explanations | Abstain; authorized manual source |
| Robotics perception monitors warehouse | Deterministic system-specific deadlines | Local qualified perception pipeline / optimized edge runtime | Hardware accelerator after whole-system validation | Independent safety stop remains outside this ML layer |

**What does success mean?** Define latency from the source timestamp to the actual operational decision, not just the inference kernel. Ask the process owner for missed-defect costs, review capacity, business outage cost, privacy and network constraints. A missed alert costs more than an extra inspection in our fictional pump example, but an alert for every asset can overwhelm the team. Threshold selection and staffing are part of the solution.

## 2. Choose the runtime, not the hype

| Technology | What it actually does | Good industrial deployment / alternative | Evidence in this volume |
|---|---|---|---|
| PyTorch / TensorFlow | Train and run native neural models | Prototyping, research or compatible serving; compare simpler ML | Actual PyTorch train; TensorFlow conversion |
| ONNX | Graph and tensor interchange, not an execution engine | Export model and preprocessing; check opset, I/O, graph support; native serialization alternative | Actual graph export/check |
| ONNX Runtime (ORT) | Runs ONNX through execution providers | CPU pump risk, edge x86; CUDA/TensorRT providers when validated | Actual CPU FP32, dynamic INT8, static QDQ |
| OpenVINO | Compiler/runtime optimized for Intel and supported devices | Intel IPC / vision station; ORT CPU alternative | Actual CPU, FP32 latency hint |
| TensorRT | GPU engine builder and optimized NVIDIA inference | Jetson/RTX line vision, bounded dynamic shape profiles | Reference build/verification recipe, GPU not available |
| LiteRT | Lightweight interpreter / delegates | Constrained device, local sensor classifier | Actual CPU float and integer inference, including negative result |
| DeepStream | GStreamer-based video analytics pipeline | Multi-camera decode/mux/infer/track/metadata | Reference SDK design; actual OpenCV baseline ingestion, no DeepStream execution |
| Triton | Network model server, schedulers/backends/model repository | Shared private CPU/GPU model service | Actual request construction; server configuration reference only |
| KServe | Kubernetes inference lifecycle/routing | Platform with multiple teams and managed serving needs | CRD reference only; no live cluster |
| FastAPI | Python API framework, not an optimized inference kernel | Scoped advisory service on top of ORT | Actual local ASGI requests |
| Docker / Kubernetes | Packaging and orchestration, not model acceleration | Repeatable private deployment, resource limits, probes | Inactive example config; no container/cluster run |
| MLflow | Tracking and approved model lineage, not edge inference | Registry upstream of release process; see Volume 12 | Signed-release lab, MLflow integration reserved for Volume 12 |
| SageMaker / Azure ML | Managed infrastructure, security boundaries, model/endpoints/jobs | Enterprise cloud when managed operational cost beats self-hosting | Design and acceptance checklist, no provisioned resources |

## 3. Learn in order

| Guide / lab | What it teaches |
|---|---|
| [Mathematical foundations](foundations.md) | Cost, calibration, latency, throughput, queuing, memory, quantization, parity |
| [Contract](contracts/telemetry-v1.json), [data generator](data.py), [training/export](model.py) | Explicit feature units, independent partitions, smallest credible baseline, ONNX graph |
| [Runtime study](runtimes.py), [LiteRT conversion](lite_convert.py), [LiteRT runtime](litert_lab.py) | Same holdout, FP32 and INT8 variants, measure decision impact rather than file size |
| [GPU lab](gpu_lab.py), [batch scheduler](batching.py), [camera pipeline](vision_pipeline.py) | Device transfers and synchronization, queue/deadline simulation, per-camera identity and stale/error handling |
| [Signed artifact](artifact.py), [advisory endpoint](serving.py), [ASGI demo](service_demo.py) | Integrity, expiry, independent approval, atomic activation, scoped authorization, failure path |
| [Framework recipes](framework-recipes.md) | Actual commands plus inactive Docker, TensorRT, DeepStream, Triton, KServe and WSL instructions |
| [Systems design](systems-design.md) | Edge/cloud/hybrid, managed vs self-host, architecture, capacity, multi-business-unit platforms |
| [Operations and business case](operations.md) | Security, safety, SLOs, runbooks, rollout, rollback, economics, training exercises |
| [Observed validation](../../reports/volume-11-validation.md) | Executed environment, metrics, known gaps; no production claim |

## 4. Run from repository root

Use Python 3.12 on a supported x86-64 host. These optional labs require substantial wheels, so install in a separate environment. Pin to a reviewed platform-compatible combination; this is an educational dependency list, not a full transitive lock/SBOM. Use your enterprise-approved package mirror; do not override its certificate checks. For NVIDIA GPU use a separately validated environment and the vendor-supported PyTorch/CUDA combination; the CPU path below is enough.

```bash
python3.12 -m venv .venv-deployment
source .venv-deployment/bin/activate
python -m pip install -r requirements-deployment.txt
# Choose an approved matching PyTorch CPU wheel; see pytorch.org/get-started/locally/.
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
python -m projects.deployment.model
python -m projects.deployment.runtimes
python -m projects.deployment.gpu_lab --device cpu
python -m projects.deployment.batching
python -m projects.deployment.vision_pipeline
python -m projects.deployment.service_demo
python -m projects.deployment.recipes.triton_client
python -m pytest tests/test_deployment_projects.py -q
```

LiteRT conversion needs a separate TensorFlow interpreter. Activate the runtime environment for the outer command; pass the TensorFlow Python to the converter subprocess.

```bash
python3.12 -m venv .venv-litert-converter
.venv-litert-converter/bin/python -m pip install -r requirements-litert-converter.txt
.venv-deployment/bin/python -m projects.deployment.litert_lab \
  --converter-python "$PWD/.venv-litert-converter/bin/python"
```

All models and generated weights are temporary or explicit local outputs outside Git. No downloads of model weights, no private data, no real machine commands, no cloud account, no GitHub Actions. GPU, containers, brokers, cameras, cluster and vendor integration need separate qualification.

## 5. Understand the lab data before running the benchmark

The fixture is not hydraulic physics. Four features use distinct units: pressure bar, temperature Celsius, vibration mm/s, utilization fraction. Train (1,600), validation (400), calibration (256) and test (800) each have independent simulated asset observations and reproducible, distinct seeds. Labels are drawn from a noisy logistic interaction function. Real maintenance uses asset/time/horizon splits, censoring, label maturity, service history, sampling/operating regime and event-level lead times (Volumes 02–04).

The logistic regression baseline is not decorative: it outperforms the small MLP in this synthetic run. The MLP exists to demonstrate runtime export and quantization. Fit preprocessing on train, select alert threshold using validation cost, fit activation ranges on calibration, evaluate on the same untouched test rows for all runtime variants. Never pick a new threshold on the test set. All runtime models are compared to the frozen Torch float prediction, not to whichever has the best test score.

The numerical experiment exposes a common trap: quantizing raw mixed-unit features together can eliminate clinically/industrially relevant small changes. Normalizing *before* quantization with an independently versioned input transformation is a possible fix, not a reason to skip target-data calibration. Even a low average error can flip threshold decisions near the boundary. Review false negatives and subgroup performance, compare decision cost and throughput; a smaller file is not a deployment approval.

![Illustrative latency stages](latency-path.svg)

![Measured decision flips and artifact size](quantization-results.svg)

## 6. Before production

A ready endpoint means it has a current approved model and its dependencies are available; live means the process runs. Neither constitutes safe machinery. Separate protective control systems, human authorization, PLC logic, fail-safe procedures and regulatory/site acceptance. The synthetic ranges are **not** permissible equipment limits. Signed artifact verification is one layer; it is not an excuse to load arbitrary executable graphs or skip provenance/review. No real endpoint or credentials appear here.

[Handbook home](../../README.md) · [Troubleshooting index](../../TROUBLESHOOTING.md) · [Roadmap](../../ROADMAP.md)
