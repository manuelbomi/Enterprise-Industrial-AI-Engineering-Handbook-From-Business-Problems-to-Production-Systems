# Customer purchase propensity — Logistic regression

**Decision:** Prioritize eligible industrial customers for a human sales
review, subject to consent, capacity and fairness requirements.

![Workflow](architecture.svg)

Synthetic features: fleet size (count), prior quote count, months since
purchase, prior service spend USD, and days since contact. The target
purchase_in_30_days is binary. No future quotes, personal attributes or
post-decision events. Real customers can recur in time; split/group by
customer for new-account validation, and verify CRM consent and exclusions.
The 30-day gap prevents the synthetic outcome horizon from overlapping
the next partition.

Logistic regression estimates p=1/(1+exp(-z)); z=b+Σw_i x_i,
dimensionless. After scaling, a coefficient of .7 for one standard-deviation
increase gives odds ratio exp(.7)=2.01, conditional on other features.
L2 penalty discourages overly large coefficients. The primary C=.2 and
baseline C=1 illustrate regularization (smaller C means more regularization
in scikit-learn); do not assume the primary choice wins. A GAM/boosted tree
may capture nonlinearities; a controlled uplift model is needed for
incremental outreach effect. See [run.py](run.py) and [common.py](../common.py).

    python -m projects.structured_ml.purchase_propensity.run

Calibration and thresholds support a review policy, with a deliberately
**hypothetical** 10% effect-on-observed-purchases assumption, $3,000 margin
and $50 contact expense. The simulation's row utility is not an identified
causal effect or realized revenue; a high-propensity customer may buy without
outreach. Randomize eligible customers to outreach vs approved control,
measure incremental conversion, cost and margin. For an actual 2 percentage
point incremental conversion in 1,000 contacts, incremental margin would
be 20×3000=$60,000 less 1000×50=$50,000 = $10,000, before other costs.
Capacity-aware precision@k and incremental value are important metrics.

Batch score approved CRM features, show reasons and uncertainty to sales,
monitor consent changes, contact frequency, subgroup performance and
customer complaints. Apply access control, retention and opt-outs. The
fallback is approved existing outreach rules, not unbounded automation.
Exercise: explain why doubling propensity does not double causal uplift.
Answer: the untreated purchase probability can also be high.
[Measured run](../../../reports/volume-01-02-validation.md).
