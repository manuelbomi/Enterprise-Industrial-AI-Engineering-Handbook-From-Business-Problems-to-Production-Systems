# Manufacturing scrap risk — XGBoost

**Decision:** Prioritize extra non-destructive quality review before final
disposition; never override engineering inspection or physical safety limits.

![Workflow](architecture.svg)

Artificial per-part data: heat input (kJ/mm), thickness (mm), humidity (%),
tool operating hours (h), gas flow (L/min), production day and later scrap
label. Heat input = ηVI×60/(1000v), where voltage V is volts, current I
amperes, travel speed v mm/min, efficiency η dimensionless. This converts
J/s to kJ/mm. Values in the generator are purely illustrative, **not** safe
or approved welding settings. Actual data should join machine operation,
lot, part, inspection and disposition with calibrated units and timestamps.

XGBoost logistic objective adds shallow regularized trees to raw log-odds.
See the [algorithm math](../README.md#how-the-algorithms-differ-mathematically)
and [run.py](run.py). Nonlinear heat/thickness interactions motivate trees,
but logistic with a physics-based interaction, SPC, DOE or vision may
be better. SHAP does not establish causal process changes.

    python -m projects.structured_ml.scrap_risk.run

Use a seven-day assumed label-maturity gap and compare the constant prior
and logistic model on identical folds. Audit batch/shift correlation in
real use; a future new-line holdout tests transfer. The illustrative
inspection costs $12, avoidable loss $150, effectiveness 50%; break-even
probability 12/75=16%. At calibrated p=.3, expected net is $10.50.
Scenario value is not measured savings; combine with actual rework and
scrap rates, added cycle time and product acceptance rules.

The [batch inference lab](batch_inference.py) verifies native XGBoost JSON
artifact serialization, SHA-256 manifest matching, input allowlist, finite
values, broad synthetic ranges, and exact prediction round trip on ten
held-out rows. Run `python -m projects.structured_ml.scrap_risk.batch_inference`.
It uses a temporary directory and raw model probabilities, not a calibrated
production policy. A real registry must authenticate and sign manifests.

MES execution records → validated per-part features → CPU batch/edge
score → inspector review → quality disposition → monitored label.
If response is missing, use the normal validated inspection plan.
Monitor feature drift, calibration, miss rates, false holds, throughput
and delayed defect labels. Escalate unsafe conditions through existing
independent machine controls, never model output.
Exercise: increase inspection cost; the review queue may shrink.
Investigate false negatives by lot, not just aggregate AP.
[Measured run](../../../reports/volume-01-02-validation.md).
