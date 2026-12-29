# Enterprise and industrial AI discipline map

Use this map alongside the [business problem index](BUSINESS_PROBLEM_INDEX.md). A discipline describes a type of engineering work; the technologies include algorithms, frameworks, platforms and practices, not interchangeable models.

| Discipline | Technologies and concepts | Starting chapter |
|---|---|---|
| Statistics | Hypothesis testing, regression, SPC, Cp/Cpk, experimental design, Bayesian statistics | [Read](chapters/01-statistics/README.md) |
| Traditional ML | Scikit-learn, XGBoost, CatBoost, LightGBM, Random Forest, logistic regression | [Read](chapters/02-structured-ml/README.md) |
| Signal processing | FFT, RMS, kurtosis, frequency bands, rolling statistics | [Read](chapters/03-signals-iot/README.md) |
| Deep learning | PyTorch, TensorFlow, Keras, LSTM, GRU, TCN, 1D CNN | [Read](chapters/04-deep-learning/README.md) |
| Anomaly detection | Isolation Forest, autoencoders, LSTM autoencoders, PatchCore, EfficientAD | [Read](chapters/04-deep-learning/README.md) |
| Computer vision | OpenCV, TorchVision, YOLO, RT-DETR, U-Net, MMDetection, Anomalib | [Read](chapters/05-vision/README.md) |
| Forecasting | Croston, SBA, TSB, exponential smoothing, DeepAR, N-HiTS, TFT, Darts | [Read](chapters/06-forecasting/README.md) |
| Optimization | MILP, linear programming, CP-SAT, Gurobi, OR-Tools, SciPy | [Read](chapters/07-optimization/README.md) |
| Generative AI | Hugging Face, LLMs, RAG, BM25, dense embeddings, FAISS, graph retrieval, LoRA/QLoRA, LangGraph, agents, MCP, vision-language models | [Read](chapters/08-generative-ai/README.md) |
| Robotics | ROS 2, SE(2)/SE(3), IK, EKF/particles, LiDAR/IMU/radar/camera, SLAM, A*/Nav2, PID/MPC, MuJoCo, fleet and safety architecture | [Read](chapters/09-robotics/README.md) |
| Data engineering | Python, SQL, Scala, Spark, Kafka, Flink, Delta/Iceberg, Arrow/Parquet, Avro, CDC, feature contracts and data quality | [Read](projects/data_engineering/README.md) |
| Cloud | AWS, Azure, Databricks, Snowflake | [Read](chapters/10-data-platform/README.md) |
| Inference | ONNX, ONNX Runtime, TensorRT, OpenVINO, LiteRT | [Read](projects/deployment/README.md) |
| Model serving | DeepStream, Triton, KServe, FastAPI, Docker | [Read](projects/deployment/README.md) |
| MLOps | MLflow, model registry, CI/CD, drift monitoring, retraining, rollback | [Read](chapters/12-mlops/README.md) |
| Business leadership | ROI, revenue, margin, build/buy/partner, Agile, mentorship | [Read](chapters/13-business-leadership/README.md) |

## How the disciplines fit together

### Statistics

Measure variation and establish whether changes improve outcomes.

### Traditional ML

Predict events and numerical outcomes from structured features.

### Signal processing

Extract meaningful information from sensor streams.

### Deep learning

Learn representations from sequences and other complex inputs.

### Anomaly detection

Detect unusual patterns; an anomaly score is not a failure probability.

### Computer vision

Measure, detect, segment and inspect visual objects.

### Forecasting

Estimate future demand and uncertainty.

### Optimization

Choose feasible actions under resource and business constraints.

### Generative AI

Support knowledge retrieval and governed tool use.

### Robotics

Estimate state, navigate and interact through validated safety controls.

### Data engineering

Build reliable, point-in-time data products.

### Cloud

Choose managed infrastructure and data platforms based on workload and cost.

### Inference

Represent and execute trained models efficiently on target hardware.

### Model serving

Package and expose inference; DeepStream specializes in streaming analytics.

### MLOps

Govern the model lifecycle and recover from failures.

### Business leadership

Translate engineering choices into business outcomes and team capability.

## Cross-disciplinary systems

Predictive maintenance combines signal processing, statistics, structured ML, data engineering and MLOps. Visual inspection combines optics, computer vision, anomaly detection, inference and independent quality controls. Inventory planning combines forecasting and constrained optimization. Enterprise assistants combine retrieval, data governance, model serving and human authorization. Business leadership connects every system to measurable outcomes.

These are learning targets, not claims that all topics have executable implementations. See [coverage](COVERAGE_MATRIX.md) and [roadmap](ROADMAP.md). CI/CD is a production engineering topic; this reference repository retains local-only validation.

## Expanded engineering learning guides

- [Signal processing and industrial IoT](projects/signal_iot/README.md)
- [Deep learning and anomaly detection](projects/sequence_models/README.md)
- [Industrial computer vision and specialist recipes](projects/industrial_vision/README.md)

**Forecasting deep dive:** [Volume 06](projects/forecasting/README.md) includes statistical, global XGB, DeepAR, N-HiTS, TFT, Darts, Prophet, StatsForecast, uncertainty scoring and inventory economics; all listed forecasting frameworks were locally executed in the synthetic experiment.

**Optimization deep dive:** [Volume 07](projects/optimization/README.md) includes LP, MILP, CP-SAT, SciPy/HiGHS, PuLP, Pyomo, OR-Tools routing, optional locally exercised Gurobi, stochastic and robust MILP, CVaR, SimPy, queueing, offline MPC, independent solution checks and business-case deployment guidance.

**Language and knowledge deep dive:** [Volume 08](projects/generative_ai/README.md) covers retrieval, source verification, actual HF/SentenceTransformer/PEFT/FAISS, visual QA, quantization, LangGraph, stdio MCP, API and tool boundaries.

**Robotics deep dive:** [Volume 09](projects/robotics/README.md) includes executed numerical/synthetic autonomy, passive MuJoCo and actual offline ROS bag examples, robotics math, reference frameworks and independently qualified safety/operations guidance.

**Data engineering deep dive:** [Volume 10](projects/data_engineering/README.md) includes actual local Arrow/DuckDB/Delta/Iceberg, Spark/Scala and Flink, simulated durable edge/stream/CDC, point-in-time features and governed publication/recovery with scoped quality and OT boundaries.

**Deployment deep dive:** [Volume 11](projects/deployment/README.md) explains inference vs training, hardware/runtime selection, same-row FP32/INT8 comparisons, latency and goodput, GPU transfer timing, camera ingestion, scoped advisory serving, signed releases, cloud/edge and industrial acceptance.

[Expanded MLOps, DevSecOps and LLMOps](projects/mlops/README.md): tested local lifecycle, governance and optional framework recipes.

[Expanded principal engineering and leadership](projects/principal_engineering/README.md): business economics, prioritization, sourcing, causal-pilot evidence, communication and mentorship.

[Volume 14 integrated capstones](projects/capstones/README.md) combine the disciplines into seven locally executable vertical slices.

[Volume 15 field reference](projects/field_reference/README.md) links all disciplines through architecture and technology selection, incident runbooks, searchable diagnostics and recovery evidence.
