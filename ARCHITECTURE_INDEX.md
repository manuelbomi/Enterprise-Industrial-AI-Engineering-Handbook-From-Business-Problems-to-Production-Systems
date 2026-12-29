# Architecture diagram index

Diagrams describe **reference patterns**, not an employer's existing production environment. SVG files are editable text.

| Diagram | What it illustrates | Safety / deployment note |
|---|---|---|
| [Six enterprise AI families](source-concept.svg) | Match problem families to mathematical tools | Explanatory taxonomy |
| [Statistical decision workflow](images/01-statistics.svg) | Measurement, process monitoring, inference and decisions | Existing conceptual illustration |
| [Industrial measurement and evidence pipeline](images/industrial-statistics-workflow.svg) | Gauges and sensors → quality checks → descriptive statistics → SPC/DOE/capability → human decision | New; no automated machinery controls |
| [Structured ML](images/02-structured-ml.svg) | Data → fitted model → business action | Validate leakage and calibration |
| [Signals and IoT](images/03-signals-iot.svg) | Sensor feature creation and maintenance | Hardware safety rules remain independent |
| [Deep learning](images/04-deep-learning.svg) | Sequence modeling | Requires asset-aware validation |
| [Vision](images/05-vision.svg) | Industrial inspection | Calibrate optics and confirm physical specifications |
| [Forecasting](images/06-forecasting.svg) | Predict demand | Forecast ≠ reorder decision |
| [Optimization](images/07-optimization.svg) | Constrained resource plans | Hard constraints in solver, not prompt |
| [Language/RAG](images/08-generative-ai.svg) | Knowledge retrieval and answer | Source permissions and citations |
| [Robotics](images/09-robotics.svg) | Perception → navigation | Independent e-stop and safety envelope |
| [Enterprise data](images/10-data-platform.svg) | Governed data products | Enforce data contract |
| [Serving](images/11-deployment.svg) | Model deployment | Validate target runtime |
| [MLOps](images/12-mlops.svg) | Lifecycle governance | Version, monitor, rollback |
| [Engineering leadership](images/13-business-leadership.svg) | Business-to-technical value | Pilot and measurable ROI |

When adding an architecture, include: input contracts, quality/authorization gates, offline training, online inference, storage, telemetry, human review, failure path, and the decision owner.

## Standalone Volume 02 reference workflows

- [Hydraulic pump risk](projects/structured_ml/pump_failure/architecture.svg)
- [Warranty estimate](projects/structured_ml/warranty_cost/architecture.svg)
- [Supplier delay](projects/structured_ml/supplier_delay/architecture.svg)
- [Resale appraisal](projects/structured_ml/resale_value/architecture.svg)
- [Sales propensity](projects/structured_ml/purchase_propensity/architecture.svg)
- [Scrap screening](projects/structured_ml/scrap_risk/architecture.svg)

## Volumes 03–05 detailed reference workflows and diagnostic images

- [Telemetry and condition monitoring](projects/signal_iot/architecture.svg), [generated waveform and spectrum](projects/signal_iot/spectral-example.svg)
- [Fleet sequence and anomaly review](projects/sequence_models/architecture.svg)
- [Vision inspection and fallback](projects/industrial_vision/architecture.svg), [generated surface, true mask and residual](projects/industrial_vision/surface-example.svg)

## Volume 06 — demand, uncertainty and replenishment

- [Forecast-to-decision workflow](projects/forecasting/architecture.svg)
- [Generated demand patterns and uncertainty diagnostics](projects/forecasting/diagnostics.svg)

## Volume 07 — constrained decisions and simulation

- [Forecast/constraints → solve → independent audit → approved proposal](projects/optimization/architecture.svg)
- [Measured LP feasible region, CP-SAT schedule, inventory and queue diagnostics](projects/optimization/diagnostics.svg)
- [Production, procurement and scheduling design patterns](projects/optimization/systems-design.md)

## Volume 08 — enterprise knowledge and bounded actions

- [Authorized retrieval, verification, review and operations](projects/generative_ai/architecture.svg)
- [Measured retrieval, fine-tuning, VLM and matrix quantization diagnostics](projects/generative_ai/diagnostics.svg)
- [Enterprise architecture, threat model and ROI](projects/generative_ai/systems-design.md)

## Volume 09 — industrial autonomy

- [Application autonomy and independent protective architecture](projects/robotics/architecture.svg)
- [Measured localization, tracking, control and passive dynamics diagnostics](projects/robotics/diagnostics.svg)
- [Synthetic map, blocked route/replan and pose graph](projects/robotics/navigation-example.svg)
- [ROS 2 and deployment](projects/robotics/ros2-and-deployment.md); [industrial safety and operations](projects/robotics/industrial-safety-and-operations.md)

## Volume 10 — industrial data products

- [Approved read-only OT sources → contracts → versioned gold → governed training, serving and decision](projects/data_engineering/architecture.svg)
- [Event time, availability and watermark boundary](projects/data_engineering/temporal-semantics.svg)
- [Measured synthetic data-quality, leakage and file-layout diagnostics](projects/data_engineering/diagnostics.svg)
- [Deployment and operations](projects/data_engineering/systems-design.md), [assurance](projects/data_engineering/operations.md)

## Volume 11 deployment

- [End-to-end edge/cloud architecture](projects/deployment/architecture.svg): read-only OT sources, contract, approved release, human review and independent protective controls.
- [Latency path](projects/deployment/latency-path.svg): illustrative stage budgets, queue and fail disposition.
- [Actual quantization comparison](projects/deployment/quantization-results.svg): decision flips and model bytes, not field performance.
- [Systems design](projects/deployment/systems-design.md) and [operations](projects/deployment/operations.md).

- [Volume 12 lifecycle architecture](projects/mlops/architecture.svg) and [progressive release/fallback](projects/mlops/release.svg): data, trust, serving and human decision planes.

- [Volume 13 business-to-production decision architecture](projects/principal_engineering/decision-architecture.svg) and [portfolio delivery gates](projects/principal_engineering/portfolio-gates.svg).

- [Volume 14 seven architecture diagrams and integration guide](projects/capstones/README.md): maintenance, quality, inventory, sourcing, lifecycle, warehouse and enterprise platform.

- [Volume 15 architecture planes](projects/field_reference/diagrams/architecture-planes.svg), [incident recovery loop](projects/field_reference/diagrams/decision-path.svg) and [pattern selection](projects/field_reference/architecture-patterns.md).
