# Business problem index — start with the decision

You do **not** need to know a model name before arriving here. Start by asking: *Which decision changes if this analysis is accurate? What does a mistake cost?*

## Business problem → technology quick reference

| If your business problem is… | Consult these technologies |
|---|---|
| Excessive manufacturing scrap | SPC, XGBoost, U-Net, DOE, causal inference |
| Unexpected equipment failures | FFT, Weibull, LSTM, XGBoost, autoencoders |
| Excessive inventory | Croston, TSB, TFT, MILP |
| Supplier delivery delays | Random Forest, survival analysis, stochastic optimization |
| Increasing warranty costs | CatBoost, reliability analysis, causal inference |
| Poor production throughput | Discrete-event simulation, CP-SAT, MILP |
| Inconsistent product quality | OpenCV, PatchCore, EfficientAD, SPC |
| High energy consumption | Regression, physics-informed ML, MPC |
| Warehouse congestion | Queueing theory, simulation, ROS 2, optimization |
| Low customer conversion | Logistic regression, uplift modeling, propensity scoring |
| Difficulty accessing enterprise knowledge | RAG, knowledge graphs, LLMs |
| High AI inference costs | Quantization, distillation, TensorRT, model routing |
| Unreliable AI deployments | MLflow, monitoring, CI/CD, canary deployments — [Volume 12](projects/mlops/README.md) |
| Difficulty justifying AI investments | ROI, NPV, TCO, sensitivity analysis |
| Decisions based on late, duplicate or inconsistent data | Data contracts, CDC, bitemporal joins, Kafka/Flink/Spark, reconciliation |
| Unreliable or stale plant data products | Edge spool, per-asset SLO, Delta/Iceberg, lineage, versioned publication and recovery |

These are candidate technologies, not a requirement to use all of them. Start with the simplest validated baseline, compare alternatives, and choose according to the decision, data, physical constraints, cost and measurable outcomes. CI/CD here refers to production-system engineering; this handbook itself uses local validation without active GitHub Actions workflows. Some topics remain planned; consult the [coverage matrix](COVERAGE_MATRIX.md) before assuming executable coverage.

## Detailed decision index

| Business question | First baseline | Candidate methods | Decision / action | Read next |
|---|---|---|---|---|
| Is hydraulic equipment likely to fail? | Rules + rolling FFT/RMS trends | XGBoost/LightGBM, survival, LSTM, AE | Review maintenance work order | [02](chapters/02-structured-ml/README.md), [03](chapters/03-signals-iot/README.md) |
| Why is a production line generating scrap? | Pareto defects, SPC, DOE | Logistic/XGBoost, segmentation, anomaly detection | Validate process adjustments, inspect parts | [01](chapters/01-statistics/README.md), [05](chapters/05-vision/README.md) |
| Did a process change truly improve yield? | Randomized controlled comparison | Confidence intervals, Welch test, blocked experiment | Keep / revert controlled change | [01](chapters/01-statistics/README.md) |
| Is gauge measurement variation too large? | Repeatability/reproducibility study | ANOVA or crossed gauge R&R | Recalibrate instrument, retrain operators | [01](chapters/01-statistics/README.md) |
| Will a supplier deliver late? | Historical late frequency | Random Forest, logistic, survival | Expedite or diversify with cost model | [02](chapters/02-structured-ml/README.md) |
| What will a warranty claim cost? | Median cost by component | CatBoost, quantile regression | Financial reserve and service triage | [02](chapters/02-structured-ml/README.md) |
| What is the resale value of equipment? | Comparable transaction prices | LightGBM, hedonic regression | Set appraisal / offer range | [02](chapters/02-structured-ml/README.md) |
| Who is most likely to buy? | Segment propensity | Logistic regression, uplift model | Choose ethically reviewed outreach | [02](chapters/02-structured-ml/README.md) |
| How many intermittent parts to stock? | Seasonal naïve, Croston/SBA/TSB | DeepAR/N-HiTS/TFT if justified (<ins>N-Hits</ins> is: Neural Hierarchical Interpolation for Time Series)| Optimize reorder quantities with MILP | [06](chapters/06-forecasting/README.md), [07](chapters/07-optimization/README.md) |
| How should production be scheduled? | Existing manual plan | MILP/CP-SAT, discrete-event simulation | Feasible schedule under hard constraints | [07](chapters/07-optimization/README.md) |
| Is a weld or assembly defective? | Calibrated geometry checks | OpenCV, YOLO/RT-DETR, U-Net, PatchCore | Hold for independent quality review | [05](chapters/05-vision/README.md) |
| What does a vibration spectrum imply? | RPM-aware band features and engineering limits | FFT, 1D CNN, TCN (Temporal Convolutional Network), LSTM | Request inspection / further testing | [03](chapters/03-signals-iot/README.md) |
| Can a technician find reliable service guidance? | Keyword retrieval | Permissions-aware RAG, LLM with citations | Technician verifies and authorizes action | [08](chapters/08-generative-ai/README.md) |
| Can a warranty analyst extract reliable fields? | OCR, templates and schema checks | Document AI / VLM / grounded LLM | Reconcile source and route discrepancies for review | [08](projects/generative_ai/README.md) |
| Can procurement accelerate document review without committing spend? | Deterministic workflow and typed proposals | LangGraph, MCP, RAG, independently authorized tools | Human approves exact proposal; host validates action | [08](projects/generative_ai/systems-design.md) |
| Can we lower generative inference costs? | Exact lookup, smaller model, scoped cache | Model routing, quantization, distillation | Choose verified cost per successful resolution | [08](projects/generative_ai/model-training-and-serving.md) |
| Can an autonomous robot move safely? | Bounded deterministic planner | ROS 2, sensors, EKF, SLAM, MPC | Motion only through validated safety layer | [09](chapters/09-robotics/README.md) |
| Can we reliably localize vehicles in repetitive or changing aisles? | Wheel odometry + independently verified pose source | EKF, particles, scan matching, SLAM, LiDAR/IMU | Reject/route unavailable state to qualified recovery | [09](projects/robotics/README.md) |
| Can several robots deliver parts without route conflicts? | Manual/fixed route and traffic review | Assignment, A*, reservations, fleet optimization | Feasible proposed task schedule; independent protective controls | [09](projects/robotics/README.md) |
| How do we validate automation in a sensitive industrial establishment? | Site/OEM requirements and qualified risk assessment | Offline simulations, HIL (Hardware-in-the-Loop)/FAT (Factory Acceptance Test)/SAT (Site Acceptance Test) plan, applicable safety and OT standards | Release only under qualified, independently reviewed evidence | [09](projects/robotics/industrial-safety-and-operations.md) |
| Can this system survive production drift? | Alerts and manual fallback | Registry, data contracts, canaries, monitoring | Roll back / retrain under review | [12](chapters/12-mlops/README.md) |
| Should we build or purchase this capability? | Transparent TCO and SLA comparison | Vendor scorecard, pilot, ROI | Build/buy/partner decision | [13](chapters/13-business-leadership/README.md) |

## The five questions to ask before any implementation
1. **What action changes?** A pretty prediction without an intervention is not business value.
2. **What do we know at decision time?** Post-failure repairs, future inspections and late-entered records create leakage.
3. **What is the cost of an error?** False alarms and misses rarely cost the same.
4. **Is simpler sufficient?** Compare engineering limits, heuristics and linear models before complex deep learning or LLMs.
5. **How will we verify the change?** Separate held-out predictive accuracy, causal effect of intervention and financial return.

Examples are generic, synthetic and not claims about any particular manufacturer's internal systems.

## Runnables for the first two volumes

- [Advanced industrial statistics](chapters/01-statistics/advanced-labs.md): gauge R&R, DOE, Bayesian defects, reliability and energy regression.
- [Six independent structured ML case projects](projects/structured_ml/README.md): pump, warranty, supplier, resale, customer, and scrap. Each has a run command, decision economics, alternatives and architecture.
- [Local benchmark evidence](reports/volume-01-02-validation.md): compare observed synthetic test results; do not confuse them with field performance.

## Runnables for Volumes 03–05

- [Signal / IoT](projects/signal_iot/README.md): noise vs fault, RPM and spectrum, hydraulic imbalance, timestamped edge features, late and duplicate events.
- [Sequence learning](projects/sequence_models/README.md): future equipment failure vs current anomaly, traditional/sequence model benchmark, drift and inspection economics.
- [Vision](projects/industrial_vision/README.md): optical measurement, assembly/defect classification, mask/box output, normal-only visual inspection and choice of edge/cloud deployment.
- [Measured local benchmark evidence](reports/volume-03-05-validation.md): actual synthetic data, not field metrics or savings.

## Volume 06 expanded demand and planning examples

See [timeline, model selection and implementation](projects/forecasting/README.md) for intermittent aftermarket parts, seasonal equipment, warranty count demand, energy contracting, capacity staffing, inventory risk, lifecycle obsolescence and portfolio reconciliation. Use forecast paths to evaluate inventory scenarios; use [Volume 07](chapters/07-optimization/README.md) when hard budget, capacity, lot-size or service constraints govern decisions.

## Volume 07 expanded decision optimization

[Production mix/lot capacity](projects/optimization/production.py), [job-shop scheduling](projects/optimization/scheduling.py), [transportation](projects/optimization/transportation.py), [van routing](projects/optimization/routing.py), [supplier selection](projects/optimization/sourcing.py), [workforce](projects/optimization/workforce.py), [optional maintenance prioritization](projects/optimization/interventions.py), [stochastic/robust stock planning](projects/optimization/inventory.py), [inspection queue simulation](projects/optimization/queueing.py), [offline energy MPC](projects/optimization/mpc.py). Read the [selection guide](projects/optimization/README.md) and [decision-product system design](projects/optimization/systems-design.md) to choose the right method and understand cost/constraints. All are synthetic and independently validated only within the stated educational fixtures.

## Volume 10 enterprise data problems

Use the [decision-first data engineering index](projects/data_engineering/README.md#1-start-with-a-business-decision) for equipment telemetry, scrap, supplier history, inventory, warranty, OEE, data isolation and reliability. [Operational assurance and incident playbook](projects/data_engineering/operations.md) distinguishes data correctness from business predictions and certified control.

## Volume 11 deployment decisions

[Business problem to runtime/architecture table](projects/deployment/README.md#1-start-with-a-business-problem): maintenance risk, edge quality, scheduled inventory/warranty, technician knowledge, robot perception and serving cost. See [capacity and cloud/hybrid selection](projects/deployment/systems-design.md), [economic worksheet and incident playbook](projects/deployment/operations.md) and [observed runtime benchmarks](reports/volume-11-validation.md). Select simplest reliable architecture, not GPU or LLM by default.

For difficulty justifying investments or selecting technology across business units, use [Volume 13 business discovery](projects/principal_engineering/business-discovery.md), [economics](projects/principal_engineering/economics.md) and [portfolio and sourcing](projects/principal_engineering/portfolio-and-sourcing.md).

For complete local decision threads from business problem through assessed policy and human advisory queue, see [the seven industrial capstones](projects/capstones/README.md).

## When an existing system breaks

Start with [Volume 15 field reference](projects/field_reference/README.md), [technology selection](projects/field_reference/technology-selection.md), and [searchable incident catalog](projects/field_reference/catalog.json). Prioritize business impact, containment, scoped evidence, independent checks and validated recovery rather than reflexively retraining.
