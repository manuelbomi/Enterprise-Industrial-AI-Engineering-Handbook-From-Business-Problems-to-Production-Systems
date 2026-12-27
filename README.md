# Enterprise & Industrial AI Engineering Handbook

**From business problems to production systems**

Imagine your first day on an industrial AI team. A manager asks you to reduce scrap, a service engineer wants to predict pump failures, and procurement wants to know which suppliers will be late. Do you need an LLM for all three? No. Start with the decision, the data and the cost of being wrong. This handbook is your reference for choosing and connecting the right tools.

This is an independent, industry-neutral learning repository. All datasets are synthetic unless explicitly identified otherwise. It is not a validated factory control system or an employer's internal architecture.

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
| Structured prediction | Logistic regression, XGBoost, CatBoost | Risk or numerical estimate |
| Images and sequences | CNN, LSTM, U-Net, RT-DETR | Detection, mask, temporal score |
| Forecasting and signals | FFT, ETS, Croston, TFT | Signal features or future demand |
| Resource decisions | MILP, CP-SAT | Feasible allocation or schedule |
| Language and knowledge | RAG, LLM, VLM | Grounded assistance |
| Physical constraints | Engineering equations, EKF, validated controls | Consistency and safe operating boundaries |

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

## How to use this at work

Read the relevant chapter, run the small lab, then use the [decision playbook](docs/decision-playbook.md) to turn the prototype into a business case. The [optional recipes](examples/optional-recipes.md) introduce specialist frameworks. The [coverage matrix](docs/coverage.md) distinguishes executed labs from reference material and future work. The [local run report](reports/local-run.txt) records observed synthetic results, not production performance.

## Maintenance

Review dependencies quarterly, keep reproducible environment locks per deployment target, update examples through pull requests and preserve old model contracts. Do not commit proprietary data, credentials, model weights or customer identifiers. License selection is left to the repository owner.
"# Enterprise-Industrial-AI-Engineering-Handbook-From-Business-Problems-to-Production-Systems" 
