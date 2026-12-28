# Volume 12 — Production MLOps, DevSecOps, LLMOps and governance

A model is not finished when training ends. Imagine a factory maintenance manager deciding whether a newly trained pump-failure model should replace the current advisory system. We need to know that the features are valid, predictions are timely, outcomes have matured, business costs improve, security controls hold and rollback is possible.

**[Open the expanded Volume 12 guide and runnable code](../../projects/mlops/README.md).** Start there for all lessons, mathematical foundations, diagrams and examples. [Measured validation and limitations](../../reports/volume-12-validation.md) | [All expanded volumes](../../EXPANDED_VOLUMES.md).

![Lifecycle and trust boundaries](../../projects/mlops/architecture.svg)

## Which tool for which problem?

| Problem | Start with |
|---|---|
| Comparing experiments | MLflow and independent holdout evidence |
| Input or model drift | fixed-bin PSI/KS, missingness, Evidently, matured outcome monitoring |
| Unreliable service | Prometheus, Grafana, OTel, latency and error budgets |
| Release governance | immutable registry, signed evidence, distinct approval and generation |
| Risky upgrades | shadow, stable canary, blue/green, rollback and abstention |
| Sensitive workloads | least privilege, SBOM/provenance, OT segmentation, policy and audit |
| RAG and agents | citation/abstention checks, ACLs, tool authorization, latency/cost |

Use the [math](../../projects/mlops/foundations.md), [systems design](../../projects/mlops/systems-design.md), [governance guide](../../projects/mlops/governance.md), and [optional framework recipes](../../projects/mlops/framework-recipes.md). The latter are not locally executed integrations.

## Try it

```bash
python -m pip install -r requirements-mlops.txt
python -m projects.mlops.lifecycle
python -m projects.mlops.experiment
python -m pytest -q tests/test_mlops_lifecycle.py tests/test_mlops_expanded.py
```

The experiment compares an incumbent, retrained candidate and simple baseline on the same synthetic holdout with delayed labels, simulates signed promotion/rollback, and restores a SQLite backup. The LLM evaluation uses fixed response fixtures, not actual model calls. No deployments, GitHub Actions, network or machine controls are involved.

## Before production

Define the decision owner, baseline, validation cohort, time horizon, cost, latency budget, data contract, artifact expiry, access control, approval and fallback. Physical safety reasoning and protective machine control remain independent of AI inference. [Original reference architecture](../../images/12-mlops.svg) and [inactive CI examples](../../docs/ci-examples/README.md) remain available.

[Return to handbook](../../README.md)
