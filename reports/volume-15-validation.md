# Volume 15 — local validation record

Executed 2026-12-28, CPU-only Linux x86-64, Python 3.12.16, NumPy 2.2.6, scikit-learn 1.10.0. Existing isolated optimization environment; no device, network service, cloud or paid infrastructure used by these runs. Dependency ranges in requirements-capstones.txt are teaching ranges rather than a production lock.

## Reproduction

~~~bash
python -m projects.field_reference.search "latency" --volume 11
python -m projects.field_reference.fault_lab
python -m pytest -q tests/test_field_reference.py tests/test_capstones.py tests/test_mlops_expanded.py tests/test_mlops_lifecycle.py tests/test_robotics_projects.py tests/test_generative_ai_projects.py
~~~

| Measured check | Result |
|---|---|
| Deterministic incident scenarios | 32/32 expected outcomes, zero failed |
| Fixture loop wall time | 0.091 seconds local, not an inference throughput benchmark |
| Targeted test suite including prior-volume regression | 96 passed, 4 skipped, 4 warnings, 17.12 seconds |
| Catalog | 15 records, one per volume; all guide paths verified by test |
| External business actions | 0 (lab has no external action adapter) |

Raw scenario records: [fault-lab.json](volume-15/fault-lab.json). The fixed fixtures have no random seed or train/test split because they check deterministic guard behavior rather than train a new model. Each expected result is declared separately from the computed output. The 96 tests include prior volume suites; this was not a full rerun of every earlier framework. Four optional tests skipped by their existing environment gates; warnings concerned existing dependency API deprecations. Review actual target versions separately.

## Representative executed observations

- 95 requests at 20 ms and five 120 ms requests against a 100 ms deadline produced p95=20 ms, good fraction=.95 and budget burn approximately 5 for .99 target.
- A .51 to .49 probability change caused one threshold flip even though absolute error was below .03.
- A transport packet received on day 3 was unavailable for day 2, available for day 3. Duplicate review was idempotent and conflicting proposal rejected.
- One of two eligible records had a matured label, so coverage=.5. The fixed-bin shifted distribution triggered the fixture rule.
- Unauthorized retrieval and action injection abstained; healthy modeled robot state was allowed only after trusted reset and a fresh cycle; communications fault latched permission false.

These are selected synthetic guard tests, not estimates of precision, recall, uptime, latency on production hardware, security assurance, or field safety. The simulated robot checks produce no real control outputs. All physical thresholds, site incident procedures, vendor integrations, independent protective functions and production evidence require separate qualified review.
