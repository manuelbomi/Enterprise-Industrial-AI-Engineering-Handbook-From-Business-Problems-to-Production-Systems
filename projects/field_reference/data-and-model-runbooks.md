# Data and model diagnostic runbooks

These are investigative sequences, not production commands. Retain the evidence, avoid changing multiple factors, and obtain operational authority before containment/recovery changes.

| Symptom / owner | First checks and evidence | Containment and recovery gate |
|---|---|---|
| SPC alarms / quality | Gauge R&R, calibration, rational subgroup, baseline limits vs specification, distribution, temperature/product mix | Hold analytical claim; qualify measurement and stable process before recalculating Cp/Cpk |
| Unexpected vibration / reliability | Raw waveform, actual sample clock, anti-alias, sensor range and mounting, RPM and order spectrum, matched regime | Mark invalid channel, approved inspection; verify repeatable physical evidence, not single FFT |
| Missing/duplicated data / platform | Contract version, key/grain, event vs receipt time, per-asset completeness, source offset, one-to-many join, watermark | Quarantine affected snapshot; reconcile source counts and idempotency; restore approved data |
| Impressive holdout / ML | Asset/time and label horizon, preprocessing fit, duplicate and post-outcome fields, calibration/prevalence | Reject suspect evaluation; rerun frozen split with independent baseline |
| Anomaly score shifts / reliability | Healthy reference regime, threshold, seasonal/operating condition, AE scale, sensor missingness | Treat out-of-distribution as unknown; qualified review, no automatic retrain |
| Vision false accepts / quality | Image focus/lighting, fixture ROI, camera/lens/calibration, annotation consistency, per-defect confusion and blank frames | Quality review; representative defects and measurement study before restore |
| Forecast underestimates parts / planning | Stockouts vs zero demand, returns, lead time, planned covariates available at origin, rolling backtest, quantile coverage | Manual replenishment review; service/cost backtest and approved constraints |
| Solver infeasible / operations | Unit and time period, hard row bounds, integrality, feasible status, small hand-solved plan; distinguish infeasible, timeout and unbounded | No proposal; produce conflict diagnosis, business owner handles genuine constraint trade-offs; independent row audit |
| RAG citations wrong / knowledge owner | Current source scope and revision, retrieved chunk, exact quote, permission before/after retrieval, model/tool versions | Abstain; restrict compromised sources; verify grounded output and scope |
| Drift alert / ML owner | Fixed bins and missingness, matched site/cohort, label maturity, outcome coverage and cost, not drift alone | Review; no automatic promotion; representative paired evidence and approved model |

## Worked numerical checks

- A 200 Hz acquisition has a 100 Hz Nyquist frequency (sample rate/2). A 130 Hz tone can alias to 70 Hz in sampled data without appropriate filtering. Do not diagnose 70 Hz as a machine fault until sampling/filtering and physical RPM are understood. See [signal labs](../signal_iot/README.md).
- A 190 bar reference differs from a 190 psi reading by units, not just scale. Store the unit contract and do not silently treat the numbers as equal. The [feature diagnostic](diagnostics.py) rejects mismatched units.
- If 50 of 100 eligible predictions have mature outcomes, label coverage = .50. Compute outcome metrics on known outcomes, and investigate selection bias separately; never count the missing 50 as healthy. See [monitoring](../mlops/monitoring.py).
- If prediction .51 becomes .49 on a quantized runtime with intervention threshold .50, absolute error .02 may be inside .03 numerical tolerance, yet the decision changed. Test both numerical and decision parity.
- An inventory plan requiring 120 units from a 100-unit confirmed supply is infeasible absent an explicitly modeled alternative. Do not round or remove constraints. See [optimization](../optimization/README.md).

## Investigation order for ambiguous failures

Reproduce on a stable fixture, compare raw vs transformed inputs, inspect model output *before* policy, validate constraints and output contract, compare deployed vs local runtime on same IDs, then reconcile operator actions and outcomes. A model may be correct while a downstream mapping is wrong. Avoid refitting until evidence identifies a model error.
