# Enterprise & Industrial AI Engineering Handbook

**From business problems to production systems**

Imagine your first day on an industrial AI team............... 

  - A manager asks you to reduce scrap, 

  - A service engineer wants to predict pump failures, 

  - and procurement wants to know which suppliers will be late. 

Do you need an LLM for all three? 

#### No. 

How then do you go about deciding what to use to solve the problems? 

Start with the whys and the business decision, the data and the cost of being wrong. The combination of the whys, the business decisions, preferred type of outcomes or result formats, available or un-available data will most likely lead you to the type of algorithm to choose to solve the problem. 

And together, they will lead you to decisioning on whether to build or buy, and the type of solution deployment needed; whether on-prem, on cloud, or a hybrid solution.   

Together, the solution decisioning dimesions will comprise of the following 5 steps (<ins>BAADE</ins>):

#### <ins>Business</ins>: What revenue, margin, quality, or operational problem are we solving? What are the likely RoI or effects on operating income (OI)?
#### <ins>Algorithm</ins>: Which model, framework, optimization algorithm, image processing, computer vision, ML, deep learning, LLM or mathematical technique is most appropriate?
#### <ins>Architecture</ins>: How do we integrate it into existing enterprise or industrial system?
#### <ins>Deployment</ins>: Should inference happen at the edge, on-prem, or in the cloud?
#### <ins>Economics</ins>: Should we build, buy, partner with a vendor or use a managed service?


---

##### This handbook is your reference for choosing and connecting the right tools.

This is an independent, industry-neutral learning repository. All datasets are synthetic unless explicitly identified otherwise. It is not a validated factory control system or an employer's internal architecture.

## WHERE TO READ THE FULL EXPANDED VOLUMES

**[OPEN THE FULL EXPANDED HANDBOOK — VOLUMES 01–15, FULL CODE AND VALIDATION](EXPANDED_VOLUMES.md)**

**Important:** The `chapters/` directory contains the original short introductions, not the whole work. 

Most full expansions are located in `projects/`. 

The index above provides direct links to all expanded guides, examples, math, diagrams and evidence. All 15 volumes contain expanded local learning material and validation evidence. [Volume 15 field reference](projects/field_reference/README.md) connects the entire handbook through architecture decisions, searchable runbooks, and tested incident fixtures. Optional framework recipes are distinguished from executed examples.

## Start here

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python -m labs.structured
python -m labs.statistics_signals
python -m labs.forecasting
python -m labs.optimization
```

For optional PyTorch and vision labs, install `torch` and `opencv-python` in a compatible environment, then run `python -m labs.deep_learning` and `python -m labs.vision`. Use separate environments for GPU, forecasting and serving stacks. No GPU is needed for the core labs.

## The six families of enterprise AI

![Original conversation concept diagram](source-concept.svg)

| Problem | Start with | Output |
|---|---|---|
| Structured prediction | Logistic regression, XGBoost  (eXtreme Gradient Boosting), CatBoost (Categorical Boosting) | Risk or numerical estimate |
| Images and sequences | CNN, LSTM (Long Short Term Memory), U-Net, RT-DETR (Real Time Detection Transformer) | Detection, mask, temporal score |
| Forecasting and signals | FFT (Fast Fourier Transform), ETS (Error, Trend, Seasonality), Croston, TFT (Temporal Fusion Transformer) | Signal features or future demand |
| Resource decisions | MILP (Mixed-Integer Linear Programming), CP-SAT (Constraint Programming – Boolean Satisfiability)| Feasible allocation or schedule |
| Language and knowledge | RAG, LLM, VLM | Grounded assistance |
| Physical constraints | Engineering equations, EKF (Extended Kalman Filter), validated controls | Consistency and safe operating boundaries |

## Business problem → technology quick reference

| If your business problem is… | Consult these technologies |
|---|---|
| Excessive manufacturing scrap | SPC (Statistical Process Control), XGBoost, U-Net, DOE, causal inference |
| Unexpected equipment failures | FFT, Weibull, LSTM, XGBoost, autoencoders |
| Excessive inventory | Croston, TSB (Teunter–Syntetos–Babai method), TFT, MILP |
| Supplier delivery delays | Random Forest, survival analysis, stochastic optimization |
| Increasing warranty costs | CatBoost, reliability analysis, causal inference |
| Poor production throughput | Discrete-event simulation, CP-SAT, MILP |
| Inconsistent product quality | OpenCV, PatchCore, EfficientAD, SPC |
| High energy consumption | Regression, physics-informed ML, MPC (Model Predictive Control) |
| Warehouse congestion | Queueing theory, simulation, ROS 2, optimization |
| Low customer conversion | Logistic regression, uplift modeling, propensity scoring |
| Difficulty accessing enterprise knowledge | RAG, knowledge graphs, LLMs |
| High AI inference costs | Quantization, distillation, TensorRT, model routing |
| Unreliable AI deployments | MLflow, monitoring, CI/CD, canary deployments |
| Difficulty justifying AI investments | ROI, NPV (Net Present Value), TCO (Total Cost of Ownership), sensitivity analysis |

These are candidate technologies, not a requirement to use all of them. Start with the simplest validated baseline, compare alternatives, and choose according to the decision, data, physical constraints, cost and measurable outcomes. CI/CD here refers to production-system engineering; this handbook itself uses local validation without active GitHub Actions workflows. Some topics remain planned; consult the [coverage matrix](COVERAGE_MATRIX.md) before assuming executable coverage.

[Explore the detailed business problem index](BUSINESS_PROBLEM_INDEX.md) for baselines, decisions and chapter links.

## Engineering discipline map

Explore the [16 disciplines and technology categories](DISCIPLINE_INDEX.md), from statistics and traditional ML through robotics, cloud, inference, MLOps and business leadership. Use this alongside the business problem quick reference.

## Handbook chapters
- [Statistics and engineering fundamentals](chapters/01-statistics/README.md) — Start with measurement, not a model.
- [Structured machine learning](chapters/02-structured-ml/README.md) — Predict an event or a number from a table.
- [Signals, IoT and predictive maintenance](chapters/03-signals-iot/README.md) — A sensor stream is not a spreadsheet until you summarize it.
- [Deep learning for sequences and anomalies](chapters/04-deep-learning/README.md) — Learn useful representations when engineered features are insufficient.
- [Industrial computer vision](chapters/05-vision/README.md) — Choose the visual output you actually need.
- [Demand forecasting and uncertainty](chapters/06-forecasting/README.md) — A forecast is not a purchase order.
- [Prescriptive analytics and operations research](chapters/07-optimization/README.md) — Predict what may happen; optimize what to do.
- [LLMs, RAG, agents and vision-language models](chapters/08-generative-ai/README.md) — Use language models for knowledge work, not every numerical prediction.
- [Robotics, autonomy and physical constraints](chapters/09-robotics/README.md) — Perception is only one part of a robot.
- [Enterprise data engineering](chapters/10-data-platform/README.md) — Reliable predictions start with reliable data products.
- [Inference runtimes and serving](chapters/11-deployment/README.md) — Training and serving are different jobs.
- [MLOps, security and responsible AI](chapters/12-mlops/README.md) — A model is not finished when training ends.
- [Principal engineering and business leadership](chapters/13-business-leadership/README.md) — Start with the executive decision and measurable outcome.

## Expanded learning modules — start with a real decision

- [Volume 01B: advanced industrial statistics](chapters/01-statistics/advanced-labs.md) — crossed gauge R&R, blocked DOE, Bayesian quality, censored reliability and energy regression.
- [Volume 02: six standalone industrial ML projects](projects/structured_ml/README.md) — code, mathematical explanations, diagrams, evaluation, cost assumptions and deployment scenarios.
- [Volume 03: signal processing and IoT](projects/signal_iot/README.md) — FFT, wavelets, order tracking, hydraulic balance and event-time simulation.
- [Volume 04: deep learning and sequences](projects/sequence_models/README.md) — PyTorch and Keras comparisons against ML, healthy-only AE and anomaly thresholds.
- [Volume 05: industrial computer vision](projects/industrial_vision/README.md) — calibrated geometry, U-Net, TorchVision, healthy-only anomaly concepts and data adapters.
- [Volume 06: forecasting and probabilistic analytics](projects/forecasting/README.md) — ETS/SARIMA/Croston/SBA/TSB, XGBoost, actual DeepAR/N-HiTS/TFT and forecasting libraries, uncertainty paths and inventory decisions.
- [Volume 07: operations research and optimization](projects/optimization/README.md) — LP/MILP, CP-SAT, supplier/workforce/maintenance, transport/routing, forecast-driven stochastic/robust/CVaR stock allocation, SimPy, queueing, MPC and deployment playbook.
- [Volume 08: LLMs, RAG, vision-language and bounded agents](projects/generative_ai/README.md) — permission-aware retrieval, actual Hugging Face/PEFT/FAISS, LangGraph, local MCP, quantization, secure design and measured evidence.
- [Volume 09: robotics, autonomous systems and industrial automation](projects/robotics/README.md) — frames, kinematics, sensor fusion, mapping/SLAM back end, planning, control, fleet simulation, actual MuJoCo and offline ROS bag, safety and operations.
- [Volume 10: enterprise data engineering](projects/data_engineering/README.md) — contracts, dual-clock features, CDC, edge spool, actual DuckDB/Parquet, Delta/Iceberg, Spark and Scala, Flink, data quality, governance, release and recovery.
- [Volume 11: cloud, edge and GPU deployment](projects/deployment/README.md) — portable ONNX/ORT/OpenVINO, LiteRT quantization, latency and batching, camera ingestion, signed advisory serving, GPU/edge/cloud recipes and acceptance.
- [Volumes 03–05 measured evidence](reports/volume-03-05-validation.md) — actual CPU results and explicit untested integrations.
- [Local verification and observed comparison report](reports/volume-01-02-validation.md) — reproducible commands, real synthetic-run metrics and outstanding limitations.

## How to use this at work

Read the relevant chapter, run the small lab, then use the [decision playbook](docs/decision-playbook.md) to turn the prototype into a business case. The [optional recipes](examples/optional-recipes.md) introduce specialist frameworks. The [coverage matrix](docs/coverage.md) distinguishes executed labs from reference material and future work. The [local run report](reports/local-run.txt) records observed synthetic results, not production performance.

## Maintenance

Review dependencies quarterly, keep reproducible environment locks per deployment target, update examples through pull requests and preserve old model contracts. Do not commit proprietary data, credentials, model weights or customer identifiers. License selection is left to the repository owner.

## Handbook development — begin here

This repository is expanding **in depth**, not just in chapter count. See the [15-volume roadmap](ROADMAP.md) and [seven capstones](ROADMAP.md#seven-capstones-definition-and-boundary). Do not assume every volume is production-complete. The [coverage matrix](COVERAGE_MATRIX.md) explicitly records executed, documented, reference and planned status.

- **New to enterprise AI?** Pick a [business problem](BUSINESS_PROBLEM_INDEX.md) and learn the cheapest reasonable baseline before selecting ML.
- **Learning industrial statistics?** Start with [Volume 01](chapters/01-statistics/README.md), [its architecture diagram](images/industrial-statistics-workflow.svg) and the runnable [statistics lab](labs/industrial_statistics.py).
- **Designing a platform?** Browse the [architecture index](ARCHITECTURE_INDEX.md), [glossary](GLOSSARY.md) and [troubleshooting guide](TROUBLESHOOTING.md).
- **Comparing algorithms?** Follow the [benchmark evidence template](BENCHMARKS.md), which distinguishes real measurements from hypothetical results.
- **Contributing or using an AI coding assistant?** Read [AGENTS.md](AGENTS.md), [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md).

### Run the expanded introductory statistics lab

~~~bash
python -m labs.industrial_statistics
python -m pytest -q tests/test_industrial_statistics.py
~~~

**Important:** This independent repository uses synthetic industrial examples. The code teaches measurement, prediction and decision-support engineering. It is not certified to control physical equipment, and no example savings constitute verified business results.

## License

MIT — see [LICENSE](LICENSE).

---


### Thank you for reading

#### Please consider giving a star if you find the repo useful. Thank you.

---

### **AUTHOR'S BACKGROUND**
### Author's Name:  Emmanuel Oyekanlu
```
Skillset:   I have experience spanning several years in data science, enterprise AI architecture and solutions, developing scalable enterprise data pipelines,
enterprise solution architecture, architecting enterprise systems data and AI applications,
software and AI solution design and deployments, data engineering, industrial intelligent vision systems, high performance computing (GPU, CUDA), machine learning,
NLP, Agentic-AI and LLM applications as well as deploying scalable solutions (apps) on-prem and in the cloud.

I can be reached through: manuelbomi@yahoo.com

Website: https://www.emmanueloyekanlu.com/
Publications:  https://scholar.google.com/citations?user=S-jTMfkAAAAJ&hl=en
LinkedIn:  https://www.linkedin.com/in/emmanuel-oyekanlu-6ba98616
Github:  https://github.com/manuelbomi

```
[![Icons](https://skillicons.dev/icons?i=aws,azure,gcp,scala,mongodb,redis,cassandra,kafka,anaconda,matlab,nodejs,django,py,c,anaconda,git,github,mysql,docker,kubernetes&theme=dark)](https://skillicons.dev)
