# Volume 01B — Measuring systems, experiments, uncertainty and reliability

If a machine starts producing rejects, what is the first thing you should do?

*Find out whether the measurements are trustworthy.* 

If they are, decide whether
the problem is a shift, a genuine difference, or an equipment failure hazard.
This section builds on the [introductory chapter](README.md).

![Industrial statistics workflow](../../images/industrial-statistics-workflow.svg)

**Run from the repository root:** `python -m labs.advanced_industrial_statistics`
and `python -m pytest -q tests/test_advanced_industrial_statistics.py`.
[Read the annotated source](../../labs/advanced_industrial_statistics.py).
These experiments use only artificial data and do not provide plant-certified
acceptance criteria. See the [observed results](../../reports/volume-01-02-validation.md).

## 1. Crossed gauge repeatability and reproducibility (R&R)

Imagine 12 machined parts, three inspectors and three readings per inspector-part
combination. Each inspector measures every part, and repetition order is
randomized and blinded to prior readings. Record part ID, operator ID, repeat,
instrument ID, time, calibration version, environmental conditions and mm.
Do not use destructive inspection for a crossed repeat design.

Model a reading as

    x_ijk = μ + P_i + O_j + (PO)_ij + ε_ijk

Here x is in mm, μ is the overall mean, P is a random part effect, O is
a random operator effect, PO is a part-operator interaction, and ε is
repeatability error. The random terms have mean zero and variances in mm².
Under independent normally distributed effects, a balanced crossed ANOVA
estimates:

    V_repeat = MS_repeat
    V_interaction = (MS_interaction - MS_repeat) / r
    V_operator = (MS_operator - MS_interaction) / (p*r)
    V_part = (MS_part - MS_interaction) / (o*r)

p, o, r are counts of parts, operators, repeats. MS is a mean square
(sum of squared deviations divided by its degrees of freedom), in mm².
Gauge variance is the sum of repeatability, operator and interaction.
Percent study variation = 100 × sqrt(V_gauge / (V_gauge+V_part)).
For example V_gauge=0.0001 mm² and V_part=0.0024 mm² gives 20%.
This is **not** percent contribution to variance (4%), nor percent tolerance.
Percent tolerance uses engineering tolerance width and an agreed study multiplier.

The code clips negative ANOVA variance estimates to zero and reports clipping;
this does not prove zero variance. For unbalanced data, nesting, missing
reads or heteroscedasticity, use a suitable mixed-effects model (e.g.,
REML through a statistical package) and uncertainty intervals. Select the
study's parts across representative variation, not cherry-picked extremes.

**Decision:** if the gauge dominates variation, improve the measurement system
before investing in defect AI. Alternative: check standards, bias, linearity,
stability, resolution, fixture variation and attribute agreement for categorical
inspections. An acceptable R&R threshold is set by the quality organization,
not this example. A $40,000 gauge improvement is preferable to a $300,000
vision system only if a measured pilot shows equivalent required capability.

## 2. Blocked factorial design and regression

A shift-to-shift material change can obscure the effect of a process modification.
We test two **coded** factors A and B, each at -1 and +1. Eight independently
sampled shifts each run all four conditions in randomized order. The response
is an illustrative quality score (units). Only authorized engineers establish
actual process settings. No operational setpoints are provided.

    y = β0 + βA A + βB B + βAB A B + Σ γj I(shift=j) + ε

β0 is the reference shift mean at coded factor zero, β coefficients and γ
are response units, I is a 0/1 indicator, and ε is error. Least squares
minimizes Σ(y - ŷ)². For βA=0.5, changing from -1 to +1 changes the average
response by 1 unit; at B=+1 and βAB=0.6 the conditional effect is 2.2 units.
The estimated interaction is 2βAB under the usual factorial effect definition;
the difference of A effects between B levels is 4βAB. The code computes t
intervals using estimated residual variance and the inverse design matrix
cross-product. It avoids including all shift dummies plus an intercept.

**Alternatives:** randomized two-arm experiment if only one factor, fractional
factorial if many factors (understand confounding), response surface for
curvature, mixed effects for correlated residuals, nonparametric or robust
uncertainty, causal inference with explicit assumptions when randomization
is impossible. Never interpret a feature importance chart as causal DOE.
Check residual plots, replicated cells, randomization, carryover, interaction
and variance assumptions. In a production trial stop or revert per the
independent approved experiment protocol.

## 3. Beta-binomial Bayesian quality monitoring

We inspected 400 independent parts and observed seven defects. A prior
Beta(1,49) has prior mean 2%, with strength 50 in shape-parameter units.
For defective count d and sample size n, likelihood is proportional to
p^d(1-p)^(n-d). With Beta(a,b), posterior is Beta(a+d,b+n-d). Here it is
Beta(8,442), so posterior mean 8/450=1.78%. All probabilities are dimensionless.
The code also reports the 95% credible interval and posterior probability
the defect rate exceeds 2%. A credible interval describes posterior
uncertainty conditional on the assumed prior and sampling model.

**When to use:** combine justified prior knowledge and current data for
stationary independent Bernoulli inspection. **When not:** strong dependence,
changing suppliers, biased sampling or labels. Use hierarchical models,
time-varying rates, or separate models by regime. Compare with binomial
Wilson intervals, p-charts and exact tests. Try Beta(1,1), then compare how
the prior influences an early 10-part pilot. Do not pick the prior after
seeing the test outcomes.

## 4. Weibull reliability with suspended observations

Suppose some hydraulic pumps failed and others were still in use at the end
of the study. Dropping all survivors biases lifetime downwards. Store asset,
install date, end date, operating-hour time, failure event flag, failure mode
and observation reason. Here t is observed operating hours, event d=1 for
failure and d=0 for right censoring. The Weibull shape k is dimensionless and
scale λ in hours:

    S(t)=exp(-(t/λ)^k)
    h(t)=(k/λ)(t/λ)^(k-1)
    log L=Σ [d_i log h(t_i) + log S(t_i)]

S is survival probability, h instantaneous hazard per hour. At k=2,
λ=5000 h and t=3000 h, S=exp(-0.36)=0.698; the hazard is 0.00024/h.
The optimization estimates log(k), log(λ) to guarantee positive parameters.
A fitted k above one suggests increasing hazard **under this model**, not
proof of a particular wear mechanism.

**Alternatives:** Kaplan–Meier with intervals for descriptive survival, Cox
proportional hazards with covariates, AFT, competing risks, recurrent-event
models. Check noninformative censoring, left truncation, usage exposure,
repair resets and population heterogeneity. No real safety-critical
replacement decision should rely on this toy model alone.

## 5. Regression and energy efficiency

A utility manager asks whether consumption rose because production increased.
Use kWh/shift as y, production units/shift and temperature °C as x.
Model y=β0+β1 units+β2 temperature+ε. If β1=2.5 kWh per additional unit,
40 more units predict 100 additional kWh holding temperature constant.
Compare later held-out MAE in kWh with a training mean. Facility load may
depend on weather, occupancy, shift, equipment state, season and tariffs.
Check residual trends, autocorrelation and heteroscedasticity; consider GAM,
time-series regression or physical energy balances. Interventions still need
a controlled counterfactual. A hypothetical 100 kWh/shift saved at $0.12/kWh
over 500 shifts = $6,000 gross, before instrumentation and labor.

## 6. Deployment and checks

A quality data mart can run these calculations nightly on approved, validated
measurement snapshots. Keep raw readings immutable; store chart/model version,
reference window, units, effect estimates, uncertainty and sample sizes in an
audited result table. Monitor instrument changes, schema violations, residual
drift and delayed maintenance events. Human review and approved independent
machine controls remain authoritative. If the assumptions are invalid,
withhold automated conclusions; retain raw measurements for investigation.

| Symptom | Investigate | Fallback |
|---|---|---|
| High gauge variation | Fixture, calibration, operator training | Reference measurement |
| Singular design | Duplicate factors or missing cells | Redesign experiment |
| Wide Bayesian interval | Sparse data or regime change | More representative inspection |
| Weibull optimizer fails | Too few failures or bad time units | Kaplan–Meier / reliability engineer |
| Energy residuals trend | Operating regime, missing covariate | Refit after approved review |

### Exercises with answers

1. Doubling repeats reduces uncertainty in repeatability estimates, but independent parts
   and operators are still needed for their variance components.
2. With βAB=0, A's effect is constant across B. With a large interaction,
   report conditional effects rather than one blanket recommendation.
3. Beta(1,1) plus 2 defects in 8 parts yields Beta(3,7), mean 30%.
4. A surviving asset contributes S(t), not f(t); treating it as failed
   systematically misrepresents lifetime. Verify the censored likelihood.
5. For 100 kWh/shift × 500 shifts × $0.12, gross benefit is $6,000;
   net benefit subtracts operating and implementation expense.

Further reading: [NIST Engineering Statistics Handbook](https://www.itl.nist.gov/div898/handbook/),
[SciPy statistics](https://docs.scipy.org/doc/scipy/reference/stats.html).
