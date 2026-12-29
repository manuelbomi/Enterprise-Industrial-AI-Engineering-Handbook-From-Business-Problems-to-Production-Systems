# Long-term roadmap — 15 volumes and seven integrated capstones

This is the **master plan**, not a claim that every section is already implemented. "Foundation" means explanatory entry content or a small lab. "Mature" means full chapter criteria in [AGENTS.md](AGENTS.md), including reproducible experiments and verified deployment guidance.

## 15 volumes

| Volume | Subject | Current evidence | Next acceptance milestone |
|---|---|---|---|
| 01 | Statistics and industrial mathematics | Introductory and advanced statistics labs locally executed; crossed R&R, blocked DOE, Bayesian, censored Weibull, energy regression | Public/approved real dataset adapters, robustness and industrial statistical validation |
| 02 | Traditional ML | Six standalone synthetic projects locally executed; chronological folds, cost policies, calibration, quantile intervals, TreeSHAP, inner-fold tuning, native batch artifact check | Event-level pump policy, wider tuning, real/approved data, authenticated serving and registry integration |
| 03 | Signals and industrial IoT | Local spectral, wavelet, causal filter, order tracking, hydraulic/Kalman and event-time simulation executed | Real sensor/approved DBC, broker integration, field validation |
| 04 | Deep learning and sequences | Asset/time isolated PyTorch LSTM/GRU/CNN/TCN, Keras, XGBoost/logistic, healthy-only AE/PCA/IForest executed | Event-level metrics, calibrated probabilities, real RUL/survival, full PINN/VAE and deployment |
| 05 | Industrial computer vision | OpenCV calibration, U-Net, TorchVision classifier/box ops, educational anomaly analogues, synthetic YOLO/COCO export executed | Real dataset and full YOLO/RT-DETR/MMDetection/Anomalib/TAO, runtime benchmarks |
| 06 | Forecasting and uncertainty | Executed rolling statistical, global XGB, probabilistic paths, inventory policy; actual StatsForecast, Darts, Prophet, DeepAR, N-HiTS and TFT | Approved ERP data, segment calibration, cold-start, larger tuning, joint supplier lead scenarios and constrained optimization |
| 07 | Operations research | Tested LP/MILP, CP-SAT scheduling, sourcing, workforce, transportation/routing, maintenance, Volume 06 forecast-driven two-stage stochastic/robust/CVaR inventory, SimPy queueing and toy MPC; SciPy/PuLP/Pyomo/opt-in Gurobi | Correlated variable-lead, sequential/multiechelon inventory, stronger baselines, large-scale constraints, real ERP/MES and field validation |
| 08 | LLMs, RAG, VLMs and agents | Locally executed scoped BM25/LSA/RRF/rerank and exact-source answer gate, BERT/SentenceTransformer/FAISS, scratch Llama full SFT/PEFT LoRA, ViT visual QA, quantization, LangGraph/MCP and FastAPI | Approved real documents, pretrained model benchmarks, full open-ended grounded generation, QLoRA, vector DB/IAM, remote MCP and GPU production evaluation |
| 09 | Robotics and autonomous systems | Executed SE(2)/SE(3), kinematics, wheel/IMU pose EKF, camera/LiDAR/radar fusion, occupancy/scan match/pose graph/particles, A*/Dijkstra audit, PID/MPC, fleet reservations, fault-gated grid mission, actual MuJoCo and offline ROS2 CDR bag; standards-aware safety/operations guide | Full ROS 2/Gazebo/Nav2/MoveIt/Isaac integration, approved sensors/continuous dynamics and independently qualified safety/site acceptance |
| 10 | Enterprise data engineering | Executed JSON Schema/Avro, Parquet/DuckDB, point-in-time features and SCD2, durable local CDC/stream/edge spool, Delta and Iceberg, Spark batch/stream checkpoint and Scala, Flink windows, quality/publication/recovery | Secured broker/MQTT/OPC UA/Debezium, live Spark/Flink cluster failure recovery, managed warehousing/feature store/cloud catalog, real data, field security and site acceptance |
| 11 | Cloud, edge and GPU serving | Executed PyTorch ONNX export, ORT/OpenVINO CPU and quantization, actual LiteRT conversion/runtime (raw vs normalized INT8), CPU timing, camera ingestion, queue simulation, signed activation and scoped FastAPI | Target-qualified CUDA/TensorRT/DeepStream/Triton server/KServe/container/cloud, sustained realistic load and persistent release/revocation governance |
| 12 | MLOps, DevSecOps and LLMOps | Executed delayed labels, drift, baseline/retraining review, signed durable registry, stable canary/rollback, backup/restore, LLMOps fixtures and security governance | Actual optional MLflow, Prometheus/OTel/Evidently, cluster/GitOps, SBOM and enterprise IAM integrations; target qualification |
| 13 | Principal engineering leadership | Executed cash/NPV/ROI sensitivity, KPI, constrained portfolio, vendor hard gates and matched cluster pilot; discovery, operating model, communication and mentorship templates | Representative data and field pilot, finance/procurement/site review and adoption |
| 14 | End-to-end industrial capstones | Seven locally executed synthetic vertical slices with shared scoped advisory ledger, measured baselines, constraints, fault tests, diagrams and deployment guidance | Actual external platform/target/site integrations and representative data |
| 15 | Architecture and troubleshooting | Executed offline catalog, contract and split checks, request SLO, queue and parity diagnostics, integrated fault fixtures; pattern/runbook library | Approved enterprise incident simulations, target hardware and site-specific validation |

**Current milestone:** Volumes 01–15 have expanded, locally tested learning labs; see [01–02 evidence](reports/volume-01-02-validation.md), [03–05 evidence](reports/volume-03-05-validation.md), [06 evidence](reports/volume-06-validation.md), [07 evidence](reports/volume-07-validation.md), [08 evidence](reports/volume-08-validation.md), [09 evidence](reports/volume-09-validation.md), [10 evidence](reports/volume-10-validation.md), [11 evidence](reports/volume-11-validation.md), [12 evidence](reports/volume-12-validation.md), [13 evidence](reports/volume-13-validation.md) and [14 evidence](reports/volume-14-validation.md). [Volume 15 evidence](reports/volume-15-validation.md). Next: deepen individual chapters using approved representative data and target integrations. Full production/vendor integration is not yet complete.

**Sequential roadmap:** (1) standards and Volume 01; (2) structured ML and signals; (3) vision and deep learning; (4) forecasting and optimization; (5) language, robotics, platform, deployment and governance; (6) leadership; (7) capstone integration and runbooks. Core examples must continue to work throughout.

## Seven capstones: definition and boundary

[Seven locally executed capstone slices](projects/capstones/README.md) implement a CPU-first subset of the following target architectures. Treat external platform integrations as reference designs unless the validation report records their actual execution.

1. **Predictive maintenance:** synthetic/approved IoT signals -> message broker -> stream features -> physics checks -> XGBoost vs LSTM -> MLflow -> maintenance review work order. Operator approves; never actuates safety controls.
2. **Manufacturing quality:** camera + process sensor simulation -> OpenCV/YOLO/U-Net/PatchCore/EfficientAD -> edge inference -> inspection review -> MES mock interface. Safe reject path is independent of ML.
3. **Aftermarket inventory:** ERP-style parts tables -> Croston/SBA/TSB/ETS + neural forecasting -> rolling-origin uncertainty -> constrained MILP -> proposed purchase orders.
4. **Supply-chain intelligence:** purchase order/supplier history -> late-delivery model -> calibrated interventions -> constrained sourcing and expedite decisions.
5. **Equipment lifecycle:** warranty claim costs + resale values -> CatBoost/LightGBM -> RBAC, cited service-manual RAG and human technician review.
6. **Warehouse autonomy:** ROS 2 Gazebo-style simulation -> cameras/LiDAR -> EKF/SLAM -> navigation -> independent emergency stop, with no real equipment actuation.
7. **Enterprise AI platform:** data contract -> batch/stream ETL -> feature tables -> MLflow experiment and registry -> edge/cloud inference -> observability, audit and rollback.

Each capstone needs: reproducible local run, synthetic fixture, no paid account required for default path, at least one failure test, architecture diagram, SLOs, safety/privacy review, measured baseline and a transparent business-case worksheet. Vendor/cloud add-ons are **optional** and not evidence of default completion.

## Prioritization rule
Prefer high-value, low-complexity, independently verifiable learning material over large untested scaffolds. Implement and test *one complete business thread* before adding dozens of placeholders. No invented production benchmarks.
