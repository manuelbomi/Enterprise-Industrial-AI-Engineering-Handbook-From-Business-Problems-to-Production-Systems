# Volume 01 — Applied statistics and industrial mathematics

> **The engineer question:** Before I choose XGBoost, a camera model, or an LLM, how can I tell whether the factory process is *actually* behaving differently? Statistics helps distinguish a real signal from normal variation.

**Estimated level:** beginner → advanced practitioner. **Requirements:** Python, NumPy, SciPy; no GPU or paid accounts. **Examples:** synthetic dimensional inspection, welding quality, gauge calibration, process trials, equipment reliability and scrap economics. This is an industry-neutral educational example, *not an automatic safety controller*.

![From measurement to evidence and action](../../images/industrial-statistics-workflow.svg)

**Continue with [Volume 01B: advanced industrial statistics](advanced-labs.md)** for crossed gauge R&R, randomized blocked factorial designs, Bayesian defect-rate estimation, energy regression and censored Weibull fitting. All five executable examples have a [local validation record](../../reports/volume-01-02-validation.md).

## Learning path

1. Understand the observation and unit: one measured part, not a stream of repeated copies; millimeters are not centimeters.
2. Check measurement system and data contract. A drifting gauge can make a working process look broken.
3. Explore distribution, median, quantiles, outliers and missingness; separate ordinary noise from special causes.
4. Monitor with an XmR (individuals and moving-range) chart. **Control limits** describe expected variation; **specification limits** describe what the customer accepts.
5. Compare groups using confidence intervals and Welch's test, accounting for sampling, clustering and dependence.
6. Run controlled experiments to determine whether a treatment caused a useful change.
7. Model reliability and lifetime with censored observations and Weibull hazard assumptions.
8. Evaluate business value using avoidable costs, intervention success, uncertainty, and actual operating expense.

### Run the lab

From repository root:

~~~bash
python -m pip install -r requirements.txt
python -m labs.industrial_statistics
python -m pytest -q tests/test_industrial_statistics.py
~~~

Code: [`labs/industrial_statistics.py`](../../labs/industrial_statistics.py) · Tests: [`tests/test_industrial_statistics.py`](../../tests/test_industrial_statistics.py) · [Assessment and solutions](../../docs/volume-01-assessment.md).

The lab creates small **synthetic** data sets using a fixed seed, prints actual computed results, and never changes external systems. All results refer only to these artificial examples.

## 1. Define the question before collecting data

Suppose the quality leader asks: “Our parts are missing a 20 mm specification. Should we buy an AI inspection system?”

You first need to establish:

- What is measured? A diameter in **mm** on each independently sampled part.
- What are specification limits? For the example, the acceptable range is 19.80–20.20 mm.
- Is the gauge accurate and repeatable? Which operators measured each part?
- Is the process stable? Did the machine, material lot or shift change?
- What is the current defect rate and cost of a defect?
- Would the answer lead to an authorized change, an inspection, or an engineering investigation?

A model trained on unreliable measurements may scale a bad decision.

## 2. Descriptive statistics, variation and process capability

Given measurements `x1, x2, ..., xn`:

- **Sample mean**: `x̄ = sum(xi)/n`, an estimate of the process center.
- **Sample standard deviation**: `s = sqrt(sum((xi-x̄)^2)/(n-1))`, an estimate of spread.
- **Median**: the midpoint after sorting, less sensitive to extreme points.
- **Quantiles**: e.g., the 95th percentile is a useful upper-tail summary, not a tolerance guarantee.
- **Bias**: the measurement or sampling process systematically favors some values.


### Brief Overview of Cp (Process Capability) and Cpk (Process Capability Index)
Cp and Cpk are process capability indices used in manufacturing to measure how well a process can produce parts within specification limits before defects (faults) occur. Rather than just counting faults after they happen, they predict the likelihood of future defects based on process variation and centering.

#### Core Uses of Cp and Cpk in Defect & Fault Measurement
- Predicting Defect Rates (Parts Per Million):
  Both indices quantify the probability that a process will produce a part outside the Upper or Lower Specification Limits (USL/LSL). A higher value means the process spread is much narrower than the tolerance window, drastically reducing expected faults.
- Isolating the Root Cause of Faults: Comparing Cp and Cpk tells engineers why defects are happening:
    - Low Cp, Low Cpk: The process has too much random variation (noise/inconsistency). Fixing faults requires reducing spread (e.g., upgrading machinery, tightening tooling, improving raw material consistency).
    - High Cp, Low Cpk: The process is very consistent, but it is off-center (drifting toward one specification limit). Fixing faults simply requires re-centering the process (e.g., adjusting a machine offset or calibration).
- Supplier Qualification & Auditing: Manufacturers require suppliers to prove a minimum Cpk (commonly 1.33 for standard parts, or 1.67+ for critical safety components) before approving them for mass production, preventing incoming faulty parts.
- Prioritizing Continuous Improvement: By tracking Cpk across multiple production lines or features, quality teams can rank which processes are at the highest risk of generating scrap or rework and allocate engineering resources there first.
- Validating Process Changes: After maintenance, tool changes, or Six Sigma projects, Cp and Cpk are recalculated to verify that the intervention actually reduced variation and defect risk.

**Cp** assumes approximately stable, normally distributed process output and a sensible within-process sigma estimate:

~~~text
Cp = (Upper specification − Lower specification) / (6 × sigma)
Cpk = minimum(Upper specification − mean, mean − Lower specification) / (3 × sigma)
~~~

Here `sigma` is the estimated process standard deviation in **mm**. For a process with mean 20.00 mm, sigma 0.06 mm and specs 19.8–20.2 mm:

- Cp = 0.4 / 0.36 = **1.111**
- Cpk = 0.2 / 0.18 = **1.111**

If the process mean moves toward the upper specification, Cp stays the same but Cpk falls. A high Cpk is not proof of measurement validity, stability, long-term reliability or zero defects. The demo uses sample sigma for illustration; formal capability reporting may require within-subgroup and long-term estimates separately.

~~~python
from labs.industrial_statistics import capability

report = capability([19.9, 20.0, 20.1, 20.0, 20.0], 19.8, 20.2)
print(report.cp, report.cpk)
# These are descriptive estimates for five synthetic readings,
# not a validated industrial capability certificate.
~~~


*If you need to calculate Cp and Cpk directly using standard libraries like numpy, you can use the equations below:*


```python
import numpy as np

# Sample measurement data and specification limits
data = np.array([10.1, 9.9, 10.0, 10.2, 9.8, 10.0, 10.1, 9.9])
usl = 10.5  # Upper Specification Limit
lsl = 9.5   # Lower Specification Limit

mean = np.mean(data)

# Estimate within-subgroup standard deviation using average moving range (for individual readings)
moving_ranges = np.abs(np.diff(data))
mr_bar = np.mean(moving_ranges)
d2 = 1.128  # Statistical constant for subgroup size n=2
sigma_within = mr_bar / d2

# Calculate Cp and Cpk
cp = (usl - lsl) / (6 * sigma_within)
cpu = (usl - mean) / (3 * sigma_within)
cpl = (mean - lsl) / (3 * sigma_within)
cpk = min(cpu, cpl)

print(f"Cp: {cp:.3f}")
print(f"Cpk: {cpk:.3f}")
```


#### Interpreting the Numbers for Fault Risk

- Cpk < 1.00: The process spread exceeds the specification limits; faults are actively being produced.
- Cpk = 1.00: The process barely fits within limits (3-sigma level), resulting in roughly 2,700 defective parts per million (PPM).
- Cpk = 1.33: The standard industry benchmark (4-sigma level), reducing expected faults to about 63 PPM.
- Cpk ≥ 2.00: Six Sigma quality level, equating to 0.002 PPM (virtually zero defects, even with slight process shifts).




### When not to use capability indices

Do not report Cp/Cpk without caveats for a mixture of two operating modes, an unstable process, poorly resolved sensor readings, drifting gauges, censored/rounded measurements or an extremely small sample. Instead investigate root causes, stratify by operating mode, confirm instrument quality and select appropriate distributional methods.

## 3. Statistical Process Control (SPC)

A production manager asks: “Did the line shift, or are these numbers just ordinary fluctuations?”

An **individuals and moving-range (XmR)** chart is one introductory approach when observations arrive one at a time and are comparable:

~~~text
Moving range MR(i) = abs(x(i) - x(i−1))
Estimated sigma = average(MR) / 1.128
Upper control limit = baseline mean + 3 × estimated sigma
Lower control limit = baseline mean − 3 × estimated sigma
~~~

The constant **1.128** is the expected range constant for adjacent pairs under a normal independent reference model. The 3-sigma formula is not a customer tolerance. Control limits are learned from a **stable historical reference**; do not recompute them after every unusual point, which can hide shifts. Autocorrelated sensors and multiple machine operating modes often need specialized chart designs.

~~~python
from labs.industrial_statistics import individuals_chart, out_of_control_indices

chart = individuals_chart([9, 10, 9, 10, 9, 10])
signals = out_of_control_indices([9.6, 20.0], chart)
print(signals.tolist())  # [1] — position 1 deserves investigation.
~~~

**Engineering actions:** inspect gauge calibration, material lot, shift changes, maintenance logs, tool wear and environmental effects. Only validated plant safety controls can make machine actuation decisions.

**Alternatives:** X-bar/R charts for rational subgroups, EWMA for small drifts, CUSUM for sustained shifts, p/u charts for proportions and defects, and multivariate charts for correlated measurements.

## 4. Confidence intervals, significance and practical impact

Suppose a process trial compares old and new equipment settings. The average scrap-related measurement fell by 0.3 units. Is the change real?

Welch's two-sample t-test allows different variances. For independent samples with sample means `mA, mB`, sample variances `sA², sB²`, and sizes `nA, nB`:

~~~text
Estimated change = mB − mA
Standard error = sqrt(sA²/nA + sB²/nB)
95% confidence interval = change ± t_critical × standard error
~~~

The t critical value uses Welch–Satterthwaite degrees of freedom, calculated in the lab. A **95% confidence interval** is a property of a repeated sampling procedure; it does not mean a 95% posterior probability that the true effect is in this particular interval. A **p-value** measures how unusual the result is under the assumed null model, not the probability that the null hypothesis is true.

The seeded synthetic randomized process trial in the lab produced an average change of approximately **−0.315**, 95% CI **[−0.643, +0.013]**, p ≈ **0.060** when locally executed. Because the CI crosses zero, do not claim a statistically established benefit from this particular sample, despite a negative observed mean change.

Real factory samples often share material batches, machine shifts and time trends. Randomly splitting individual sensor rows breaks independence; design randomization and variance estimation at the **proper experimental unit** (e.g., machine shift or production lot).

## 5. Design of experiments (DOE): learn what causes the change

A common example: welding quality varies with current, travel speed and shielding gas flow. Instead of changing one setting arbitrarily, plan a small, **engineer-approved** factorial study:

| Factor | Low | High |
|---|---:|---:|
| Welding current | 220 A | 260 A |
| Travel speed | 300 mm/min | 380 mm/min |
| Gas flow | 14 L/min | 20 L/min |

A 2³ full factorial uses eight factor combinations before replication. Randomize trial order where safely possible, block by known nuisance factors (shift, lot) and measure yield and physical inspection outcomes. Analyze main effects and interactions, not just individual p-values. **Do not treat these illustrative values as safe operating setpoints.** An engineer must define process-safe limits, tooling constraints and experiment permission.

**When to choose DOE over ML:** you can manipulate controllable settings safely and need to identify causal changes. Choose observational ML when predicting risk from existing data without controlled experiments. Combine them when a predictive model proposes promising ranges and DOE verifies causality.

## 6. Measurement system analysis (MSA): can we trust the label?

In a simple crossed gauge study, several operators measure every part repeatedly. Store data with dimensions **parts × operators × repetitions**. Three variation sources matter:

- **Part-to-part variation:** genuine product differences.
- **Repeatability:** same gauge/operator measures the same part repeatedly.
- **Reproducibility:** different operators/gauges produce systematically different measurements.

The lab's `introductory_gauge_study` reports pooled within-cell repeatability and the observed **range of operator means**. That latter range is a **screening diagnostic** only. It does not replace formal random-effects ANOVA gauge R&R or acceptance calculations. A full industrial study should incorporate part/operator interactions, bias, stability, linearity and resolution.

If a defect label comes from a biased gauge, even a 99%-accurate neural model can reproduce the bias.

## 7. Reliability engineering and censoring

A maintenance engineer asks: “What is the chance that a pump still operating after 4,000 hours will fail within the next 500 operating hours?”

A common baseline lifetime model is Weibull:

~~~text
F(t) = 1 − exp(−(t / eta)^beta)
S(t) = exp(−(t / eta)^beta)
P(failure in next h | survived to t)
  = 1 − S(t+h) / S(t)
~~~

- `t` = current operating age, in hours.
- `h` = next operating horizon, in hours.
- `eta` = positive scale parameter in hours.
- `beta` = positive shape parameter.
- `F(t)` = cumulative failure probability *by* time t.
- `S(t)` = probability of surviving *past* t.

For beta > 1, Weibull hazard tends to increase with age; beta = 1 implies constant hazard, and beta < 1 implies decreasing hazard. This is a modeling property, not proof of a particular equipment failure mechanism.

~~~python
from labs.industrial_statistics import weibull_next_hours_probability

risk = weibull_next_hours_probability(
    current_hours=4000,
    horizon_hours=500,
    shape=2.0,
    scale_hours=10000,
)
print(round(risk, 4))  # 0.0416 under the stated synthetic assumptions
~~~

**Important:** a still-functioning asset observed for 4,000 hours is *right-censored*, not a recorded failure at 4,000 hours. Real survival model fitting must handle censoring and asset heterogeneity. Compare Kaplan–Meier estimates, Cox proportional hazards, Weibull models, XGBoost survival and sequence models where appropriate. Do not use a classification probability interchangeably with a Weibull hazard.

## 8. ROI: connect process change to a financial decision

Illustrative decision: 500,000 parts/year, scrap rate 4%, proposed **30% relative** reduction, $150 avoidable cost per scrap item, and $250,000 annual program cost.

~~~text
Avoided items = 500,000 × 0.04 × 0.30 = 6,000
Gross avoided cost = 6,000 × $150 = $900,000
Net value = $900,000 − $250,000 = $650,000
ROI = $650,000 / $250,000 = 260%
~~~

A 30% **relative** reduction from 4% becomes 2.8% scrap, not negative 26% scrap. This is a **scenario**, not measured savings. Include implementation uncertainty, partial effectiveness, warranty/quality rework, false alarms, lost throughput, additional operator time, validation and cyber costs. Validate value with a controlled pilot and agreed baseline.

Use `annual_scrap_value` in the lab to recalculate these assumptions; compare optimistic, base and conservative outcomes.

## 9. Deployment and production system design

See the architecture diagram above. A credible statistics product needs:
1. **Ingestion:** calibrated gauge readings with part, lot, timestamp, sensor ID, units and version.
2. **Validation:** schema and bounds checks, measurement-system provenance, missing-data flags and clock alignment.
3. **Analysis:** descriptive summaries, SPC alerts, hypothesis tests and a controlled capability report.
4. **Communication:** quality dashboards showing chart evidence, process context, CIs and defect economics.
5. **Human decision:** quality engineers investigate, approve experiments or adjust monitoring; independent safety interlocks always prevail.
6. **Operations:** monitor data drift, gauge replacement, baseline changes, access controls, audit records and false alarms.

A suitable initial deployment is a scheduled **batch quality report**, not an always-on neural service. For low-latency process signals, reuse governed Kafka/Flink features and validated data contracts. A semantic LLM assistant may **summarize** approved statistical reports, but does not compute process limits or make safety decisions on its own.

## 10. What to benchmark next

| Question | Transparent baseline | More advanced alternative | Guardrail |
|---|---|---|---|
| Has the process shifted? | XmR chart | EWMA/CUSUM, change-point detection | Stable reference, multiple-test policy |
| Is the new process better? | Randomized Welch comparison | Hierarchical/bayesian or blocked design | Appropriate assignment unit |
| Is the gauge reliable? | Crossed repeats, screening | Mixed-effects ANOVA gauge R&R | Instrument calibration |
| Will a component fail? | Weibull, engineering rule | Cox/AFT, XGBoost survival, LSTM | Censoring, time split, false alerts |
| Why is scrap rising? | Pareto + SPC | DOE, XGBoost with SHAP, causal models | Interventions and physical constraints |

**Further reading:** [NIST Engineering Statistics Handbook](https://www.itl.nist.gov/div898/handbook/), [SciPy statistics](https://docs.scipy.org/doc/scipy/reference/stats.html), [SciPy reliability distributions](https://docs.scipy.org/doc/scipy/reference/stats.html#continuous-distributions).

## 11. Exercises and troubleshooting

- Calculate Cp/Cpk for a sample by hand and confirm the implementation.
- Move the process mean toward the upper spec without changing variance. Why does Cpk fall while Cp stays steady?
- Replace the XmR baseline with drifting observations. Why is the chart unreliable?
- Add a third operator with +0.08 mm bias. What happens to the operator-mean range?
- Vary the randomized experiment sample size. Do the confidence intervals generally narrow?
- Compare `F(4500)` with `P(T <= 4500 | T > 4000)`. Why are they different?
- Vary scrap reduction from 10% to 40% and find the break-even relative reduction.

**Common errors:** assuming control limits equal specifications, confusing statistical with economic significance, measuring the same part many times and treating repeats as independent, calculating Cp/Cpk for unstable mixtures, treating a surviving asset as a failure, using future outcomes as predictive features, and reporting scenario ROI as realized benefit.

See [worked assessment](../../docs/volume-01-assessment.md), [glossary](../../GLOSSARY.md), [troubleshooting](../../TROUBLESHOOTING.md), [benchmark evidence requirements](../../BENCHMARKS.md), and [problem-selection index](../../BUSINESS_PROBLEM_INDEX.md).

[Return to handbook](../../README.md)
