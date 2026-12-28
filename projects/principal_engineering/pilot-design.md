# Evaluating business impact: experiments and causal reasoning

Model quality is evidence that a prediction may be useful. It is not evidence that a deployed intervention creates incremental value. A warning may be ignored, a scheduled inspection may prevent the event, an operator may already know the risk, or a site may change material suppliers at the same time.

## 1. Define the intervention and estimand

For manufacturing quality: control = approved current SPC/inspection process; treatment = same qualified procedures plus an advisory review queue. Primary estimand (intention to treat, ITT) = effect of assigning the new advisory workflow, not effect among only those who complied. Decide population (eligible line/product/shift), unit of assignment (line or plant when contamination is possible), outcome (scrap/1,000 comparable units), period, exposure, metadata, exclusions, stopping rules, minimum practically valuable effect, safety and non-inferiority guardrails before assignment. Record both arms regardless of adoption; do not remove inconvenient outcomes or tune metrics after seeing results. Keep traditional protective controls in both arms.

Randomized A/B when ethical and approved is strongest for this design. Cluster randomize if employees or machinery share workflow. Matched-pair randomization balances known differences: match similar lines by product, baseline, regime and throughput then randomly assign one per pair. Check assignment integrity, logging completeness, interference, compliance, missingness, seasonality and outcome definitions. If time staggered, consider stepped-wedge with calendar/time confounding and suitable analysis; not automatically valid. For safety-critical changes, use approved simulation/shadow evaluation and qualified assurance, not randomization of protective controls.

## 2. Worked difference-in-differences

For pair i let T_before and T_after be treated line rates (scrap/1,000), C_before and C_after control. d_i=(T_after−T_before)−(C_after−C_before). Example T=50→40, C=48→45: d=(-10)-(-3)=-7 scrap/1,000. Equal-pair estimate θ=Σd_i/n, n=# independent matched pairs. Negative implies less scrap in the treatment assignment under these definitions. If exposure sizes differ substantially, equal-pair effect does not equal overall unit-weighted effect; pre-specify weighting and analyze appropriately.

For randomized paired assignments under the sharp null of no effect, swapping treatment labels in each pair flips d_i's sign. Enumerate all 2^n assignments and compute p = (# absolute mean differences at least as extreme as observed)/2^n. Example two pairs with d=(-10,-10) have four signs; two extremes, p=.5. This assumes actual independent randomized assignment and sharp null; not a generic permutation test on matched observational data. The lab simulates 12 independent pairs (24 lines), computes exact 4,096 sign patterns and an equal-pair bootstrap percentile interval by resampling pairs (2,000 seeded draws). Small-sample interval is descriptive, not a precise guarantee. Include uncertainty and impact in actual units.

In an observational difference-in-differences, parallel untreated trends, no concurrent differential interventions, stable composition and appropriate treatment timing are vital; inspect pre-period trends and sensitivity. Propensity score matching/weighting can help measured confounding but cannot fix unmeasured confounding. Interrupted time series needs enough periods, seasonality and concurrent-event assessment. Ask a statistician for credible design where randomization is not feasible. See [Volume 1](../../chapters/01-statistics/README.md).

## 3. Translate a measured effect into economics

The synthetic estimate is roughly -8.22 scrapped units per 1,000. If a comparable future period has 100,000 eligible units and $40 avoidable cash per scrap, illustrative gross estimate is 8.22×100×$40≈$32,880. This extrapolation assumes comparable mix/exposure and sustained effect. Subtract additional inspection, rework, integration, downtime, support and false-reject costs. If the lower-benefit end of the interval is 6.05 fewer scrap/1,000, gross is $24,200 instead; account for uncertainty and transportability. Do not claim saved revenue from each prevented scrap without checking demand and cost.

## 4. Decision gates

- **Data readiness:** authorized, comparable baseline and validated gauge/labels; no leakage.
- **Model readiness:** holdout split by relevant unit/time, baseline and calibration, costs/slices, robustness.
- **Workflow readiness:** operator training, standard procedure, action capacity; model abstention and manual fallback.
- **Pilot readiness:** approved controls unchanged, preregistered metrics, assignment plan, minimum evidence, independent site acceptance.
- **Scale decision:** effect and intervals compared with economic hurdle; all independent mandatory guardrails pass. Weak or conflicting evidence means hold/extend using approved plan, not post-hoc endpoint fishing. Stop for safety/security incidents.
- **Post-scale:** repeat monitoring and benefit realization by site; update forecasts, owner and expiry.

## 5. Practice

Run `python -m projects.principal_engineering.demo`. The simulation assigns the advisory effect by construction; it is not a real manufacturing study. In a copy change effect to zero, vary noise or use fewer pairs, compare exact p-values. Avoid interpreting a non-significant result as proof of no effect. Validate sample size and power for your chosen effect/variance before real work; cluster design matters more than raw row count. Separate model holdout data from prospective intervention evaluation.

[Return to Volume 13](README.md).

### Rough planning calculation and review gate

For a two-sided paired mean test, the normal approximation is n = ceil(((z_(1−α/2)+z_power) × σ_d / δ)^2). Here n is independent pairs, α is false-positive tolerance, power is target probability of detection under the assumed effect, z denotes standard normal quantiles, σ_d is SD of pair differences (scrap/1,000), and δ is the minimum detectable effect (same units). For δ=5, σ_d=8, α=.05 and power=.80, n≈21 independent pairs. Estimate variance from representative pre-pilot evidence; refine for exact/cluster design, attrition, multiple outcomes, and finite sample.

The demo's 12-pair synthetic pilot is a teaching illustration, not powered field evidence. The separate review function blocks insufficient sample, inadequate interval against a predeclared practically valuable reduction, and any missing mandatory site/security/quality/workflow/rights gate. Even when all pass it returns eligibility for independent review, never authorization.
