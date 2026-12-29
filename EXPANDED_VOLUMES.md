# OPEN THE EXPANDED HANDBOOK

> **This is the primary navigation page.** Most original pages in `chapters/` were retained as short conceptual introductions. The actual expanded lessons, mathematical explanations, commented Python implementations, illustrations, practical exercises, and validation records are in `projects/`. **Reading only `chapters/` will give an incomplete impression of what was built.**

| Volume | Open the full detailed guide | Validation report | Status |
|---|---|---|---|
| 01 | **[Statistics and industrial mathematics](chapters/01-statistics/README.md)** | [Local evidence](reports/volume-01-02-validation.md) | Expanded |
| 02 | **[Structured machine learning](projects/structured_ml/README.md)** | [Local evidence](reports/volume-01-02-validation.md) | Expanded |
| 03 | **[Signals and industrial IoT](projects/signal_iot/README.md)** | [Local evidence](reports/volume-03-05-validation.md) | Expanded |
| 04 | **[Deep learning and sequences](projects/sequence_models/README.md)** | [Local evidence](reports/volume-03-05-validation.md) | Expanded |
| 05 | **[Industrial computer vision](projects/industrial_vision/README.md)** | [Local evidence](reports/volume-03-05-validation.md) | Expanded |
| 06 | **[Forecasting and probabilistic analytics](projects/forecasting/README.md)** | [Local evidence](reports/volume-06-validation.md) | Expanded |
| 07 | **[Operations research and optimization](projects/optimization/README.md)** | [Local evidence](reports/volume-07-validation.md) | Expanded |
| 08 | **[Enterprise LLMs, RAG and agents](projects/generative_ai/README.md)** | [Local evidence](reports/volume-08-validation.md) | Expanded |
| 09 | **[Robotics and autonomous systems](projects/robotics/README.md)** | [Local evidence](reports/volume-09-validation.md) | Expanded |
| 10 | **[Enterprise data engineering](projects/data_engineering/README.md)** | [Local evidence](reports/volume-10-validation.md) | Expanded |
| 11 | **[Cloud, edge and GPU deployment](projects/deployment/README.md)** | [Local evidence](reports/volume-11-validation.md) | Expanded |
| 12 | **[Production MLOps and DevSecOps](projects/mlops/README.md)** | [Local evidence](reports/volume-12-validation.md) | Expanded (optional vendor recipes unexecuted) |
| 13 | **[Principal engineering and leadership](projects/principal_engineering/README.md)** | [Local evidence](reports/volume-13-validation.md) | Expanded |
| 14 | **[Seven industrial capstones](projects/capstones/README.md)** | [Local evidence](reports/volume-14-validation.md) | Expanded — seven local slices |
| 15 | **[Architecture and troubleshooting](projects/field_reference/README.md)** | [Local evidence](reports/volume-15-validation.md) | Expanded — field reference and fault fixtures |

## How to use this handbook at work

1. Choose a business problem from [the business-problem index](BUSINESS_PROBLEM_INDEX.md); select a baseline and define how success will be measured.
2. **Open the full detailed guide above** — not just the short `chapters/` introduction. Open its associated Python source files and SVG architecture diagrams in the same `projects/` directory.
3. Read the corresponding validation report, including synthetic-data assumptions, tested versus reference-only vendor integrations, and known gaps.
4. Follow the [architecture index](ARCHITECTURE_INDEX.md), [coverage matrix](COVERAGE_MATRIX.md), [benchmark discipline](BENCHMARKS.md), and [troubleshooting reference](TROUBLESHOOTING.md).
5. Before applying any example to sensitive manufacturing, obtain approved representative data, site/OT security and engineering review, qualified independent protective controls, and documented operational acceptance. **None of the example algorithms is a certified machine safety controller.**

## What is still incomplete

Volumes 01–15 include expanded local learning labs and measured evidence. Volume 12 includes executed delayed-label, signed registry, rollback/recovery and LLMOps fixture labs; MLflow, observability and cluster integrations remain optional reference recipes. Volume 13 includes executed synthetic business economics, portfolio, vendor and causal-pilot labs and leadership templates. Volume 14 has seven locally executed integrated reference slices; live enterprise integrations remain target designs. Volume 15 adds a searchable catalog covering every volume, architecture patterns, diagnostic functions, local incident exercises and templates. Some optional frameworks are recipes rather than executed implementations. See [coverage](COVERAGE_MATRIX.md).

**Cost policy:** This educational repository has no active GitHub Actions workflows. CI/CD is discussed as an engineering topic but runs are not enabled here. [Inactive teaching example](docs/ci-examples/README.md).
