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
| LP/MILP, SciPy/HiGHS, PuLP, Pyomo, optional local Gurobi | [Volume 07 production](projects/optimization/README.md#3-product-mix-lp-milp-duals-and-multi-objective-optimization) | Executed LP relaxation, exact integer, enumeration, solver equivalence and epsilon constraints | Representative-scale solver, IIS workflow, real capacity/cost data |
| CP-SAT, transport/routing, sourcing, workforce, interventions | [Volume 07](projects/optimization/README.md) | Executed hard-constraint checks, baseline and solver/heuristic comparisons | Flexible/job changes, real logistics, labor and supplier constraints, causal validation |
| Stochastic / finite-scenario robust / CVaR inventory | [Volume 07 inventory](projects/optimization/inventory.py) | Executed common first-stage plans, Volume 06 paths, fresh scenario/actual holdouts, cost and feasibility audits | Correlated scenarios, sequential constrained purchases, variable lead and multi-echelon, representative ERP |
| Queueing, SimPy and MPC | [Volume 07](projects/optimization/README.md) | Analytical M/M/c, 16 paired replications, offline energy buffer toy receding horizon | Real distributions, control plant/safety integration and field validation |
| YOLO, RT-DETR, MMDetection | [Vision framework recipes](projects/industrial_vision/framework-recipes.md) | Synthetic YOLO/COCO data export executed; framework training reference | Actual loader, training, mAP, export/inference integration |
| PatchCore, EfficientAD, Anomalib | [Vision anomaly concepts](projects/industrial_vision/anomaly.py), [recipes](projects/industrial_vision/framework-recipes.md) | Small normal patch-memory and teacher/student analogues executed, not full architectures | Actual Anomalib models, real normal/defect benchmark, hardware |
| DeepAR, N-HiTS, TFT, Darts, StatsForecast, Prophet | [Actual optional framework benchmark](projects/forecasting/library_benchmarks.py) | Six commands executed CPU, same-row baseline, small neural budgets, TFT unknown-target invariant | Larger panel, inner tuning, probabilistic hierarchy and real deployment |
| NVIDIA TAO, TensorRT, DeepStream | `examples/optional-recipes.md` | Reference guidance | Hardware/SDK integration tests |
| ONNX, ORT, OpenVINO, Triton, LiteRT, KServe | Chapter 11 and optional recipes | High-level reference | Verified serving endpoints and deployment contracts |
| BM25, LSA, dense embeddings, FAISS, RRF/rerank, RAG and graph retrieval | [Volume 08](projects/generative_ai/README.md) | Executed separated-family retrieval and deterministic source/ACL verification, graph traversal and contrastive BERT | Real approved documents, pretrained/cross-encoder retrieval, open-ended generation, remote vector store |
| Transformers, LoRA, VLM, quantization | [Volume 08 model engineering](projects/generative_ai/model-training-and-serving.md) | Executed scratch Llama full SFT/PEFT LoRA and merge, ViT closed-answer visual QA, 4/8-bit toy matrix | Pretrained weights, real image/text QA, QLoRA/distillation, hardware serving |
| Agentic workflows, MCP and FastAPI | [Volume 08 systems design](projects/generative_ai/systems-design.md) | Actual deterministic LangGraph, local MCP, strict model-tool gateway, mock human approval and idempotency, scoped cache tests | Live model orchestration, production identity, remote MCP, persistent transactional enforcement and concurrent testing |
| Mobile and manipulator kinematics, wheel/IMU and LiDAR/camera/radar fusion | [Volume 09](projects/robotics/README.md) | Executed transforms, FK/IK, paired EKF tests, simulated nonlinear tracking and assignment | Actual devices, calibration, ego motion, multifault validation |
| SLAM/localization, route planning and control | [Volume 09 mathematics](projects/robotics/robotics-math.md) | Executed known-pose grid/scan match, pose graph/false loops, particle localizer, footprint/A* and Dijkstra, P/PID/MPC, geometric tracking | Real SLAM/Nav2, vehicle dynamics, representative target runtime |
| Fleet orchestration, simulation and safety | [Volume 09 safety/operations](projects/robotics/industrial-safety-and-operations.md) | Executed assignment/reservations, abstract fault-latching mission and actual passive MuJoCo; standards-informed design guidance | Real fleet, qualified risk/safety architecture, FAT/SAT, authorization and commissioning |
| ROS 2, Gazebo, MoveIt 2, Isaac Sim | [Volume 09 ROS/deployment](projects/robotics/ros2-and-deployment.md) | Actual offline rosbags Jazzy CDR/bag read/write and fault audit; read-only rclpy and EKF YAML syntax/reference only | Real ROS middleware, Nav2, SLAM Toolbox, physics/contact, driver and runtime integration |
| Data contracts, JSON Schema/Avro, medallion, SQL and temporal features | [Volume 10](projects/data_engineering/README.md) | Executed scoped version adapters, real Parquet/DuckDB gold and 28 independent oracle matches, SCD2, bitemporal corrections/labels | Representative source data, versioned registry, warehouse IAM and actual feature store |
| CDC, streaming, edge, Kafka/MQTT/OPC UA | [Volume 10 architecture](projects/data_engineering/systems-design.md) | Executed SQLite replay/rollback, tombstones, watermark+offset and bounded spool; Kafka, Debezium, MQTT and OPC UA reference only | Real secured connectors, partitions/transactions/rebalance, device/gateway acceptance |
| Spark, Scala, Flink, Delta Lake, Iceberg | [Volume 10 recipes](projects/data_engineering/framework-recipes.md) | Actual local Spark batch/stream restarts, Scala shell, Flink bounded windows, Delta MERGE and Iceberg SQL catalog snapshots | Multi-node failure, multiwriter catalog/remote object store, actual external connectors |
| Governance, publication, monitoring and DR | [Volume 10 operations](projects/data_engineering/operations.md) | Executed per-asset outage SLO, mock roles and CAS rollback, actual SQLite backup/restore/replay; managed Databricks/Snowflake/AWS/Azure and Feast reference only | Production identities/policies, governance/catalog lineage, actual paid/cloud/site integration and RPO/RTO |
| Business ROI, build/buy/partner, mentorship | `docs/decision-playbook.md`, Volume 13 | Reference | Worked financial models and communication scripts |
| Seven vertical capstones | `ROADMAP.md` | Planned | Complete integrated applications |

**Evidence policy:** Never mark a tool "tested" solely because a code snippet was written, an import succeeded, or a hypothetical benchmark was described. Local tests verify small algorithms and invariants; they do not establish industrial field safety, model calibration or actual ROI.

See [Volumes 01–02 validation](reports/volume-01-02-validation.md) for actual metrics and reproducible commands.

See [Volumes 03–05 validation](reports/volume-03-05-validation.md) for executed comparisons and limitations.

See [Volume 06 validation](reports/volume-06-validation.md) for local results, uncertainty and inventory limitations.

See [Volume 07 validation](reports/volume-07-validation.md) for actual local execution, exact vs heuristic status, risk/queue metrics and limitations.

See [Volume 08 validation](reports/volume-08-validation.md) for actual retrieval and model results, tool permissions, local MCP/API and explicit remaining gaps.

See [Volume 09 validation](reports/volume-09-validation.md) for actual offline robotics and simulator results, fault tests and unexecuted ROS/safety integration boundaries.

See [Volume 10 validation](reports/volume-10-validation.md) for measured local data-engineering results, release and recovery invariants, explicit unexecuted integration boundaries.
