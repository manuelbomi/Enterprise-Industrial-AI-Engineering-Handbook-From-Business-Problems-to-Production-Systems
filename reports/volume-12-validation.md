# Volume 12 local validation — December 28, 2026

## Environment and scope

Python 3.12.16, NumPy 2.3.5, scikit-learn 1.8.0, cryptography 50.0.0; Linux x86_64, CPU. No network, cloud, real factory data, GPU, physical control or live LLM. Experiments use seeds 12–16 and independent synthetic asset episodes of sizes 1800 (initial training), 600 (initial validation), 1000 (shifted retraining), 600 (shifted validation), 1200 (final shifted holdout). These are disjoint simulated periods, not a claim about real fleet sampling. Thresholds are selected on the appropriate validation period using fixed $50 FP and $500 FN illustrative cost. The holdout is shared by all three policies and not used to fit or tune.

Reproduce from repository root:
```bash
python -m pip install -r requirements-mlops.txt
python -m pytest -q tests/test_mlops_lifecycle.py tests/test_mlops_expanded.py
python -m projects.mlops.experiment
```

**11 tests passed**, one upstream pytest plugin deprecation warning. Raw [experiment JSON](volume-12/experiment.json); actual latency varies by host and run. Test scope: foundation PSI/cost/promotion, delayed and invalid labels, duplicates, fixed missing bins, tamper/evidence/immutability, scope, wrong signer/action, stale generation, explicit rollback, expiry, revoke, restore, stable rollout, LLM fixtures and end-to-end synthetic run. Cross-volume suite not rerun in this validation.

## Measured synthetic outcome comparison

| Policy | Matured observations | Illustrative error cost USD | Site A/B AP | Site A/B recall |
|---|---:|---:|---:|---:|
| baseline | 1200 | 30,850 | 0.488 / 0.483 | 1.000 / 1.000 |
| champion | 1200 | 39,750 | 0.810 / 0.784 | 0.959 / 0.907 |
| challenger | 1200 | 29,950 | 0.809 / 0.786 | 1.000 / 1.000 |

Fixed-bin pressure PSI = 0.8076. At day 108 each version has 960/1200 matured outcomes (80% coverage), below the 95% review threshold. At day 114, 1200/1200. The candidate clears the illustrative matched-count/cost review against both incumbent and dummy, but that is not production authorization or proof of statistically significant superiority. The simple constant baseline beats the incumbent on this shifted holdout — retain it. Paired identity is guaranteed by this generator, not by count equality in real systems. See JSON for per-site precision, prevalence, Brier and ROC AUC.

## Local runtime and release drill

- 200 actual local JSON inference calls: p95 0.0436 ms, p99 1.7826 ms, no observed failed calls in this small successful loop. This excludes network, feature retrieval, concurrency, server and production load.
- Stable 10% cohort: 120 of 1200 simulated assets. The health gate requests outcome review, not promotion.
- Actual Ed25519 verification, SQLite pointer and audit transaction: v1 generation 1 → v2 generation 2 → approved rollback v1 generation 3. Actual backup restored into a separate SQLite file and resolved the expected artifact bytes/generation using the independently pinned public keys.
- The promotion/rollback drill uses explicit simulated approval keys, separate from the cost review; no automatic approval, IAM, shared KMS, distributed rollback or actual site recovery claim.
- Deterministic LLM fixture: good 2/2 citation-proxy checks, zero forbidden attempts; adversarial 1/2, one forbidden attempt, review blocked. Simulated token prices and latency, not provider measurements. No claim of semantic grounding.

## Unexecuted integrations / acceptance gaps

MLflow, Prometheus/Grafana, OpenTelemetry, Evidently, Argo CD/Rollouts, KServe, container scanning/SBOM and cloud platform recipes are optional, documented and not executed here. Before industrial use, validate vendor versions, actual IAM/KMS, independent audit/revocation state, signed policy evidence, real site/representative data, intervention effectiveness, uncertainty, workload capacity, disaster recovery and qualified independent safety boundaries. No active GitHub Actions were introduced.
