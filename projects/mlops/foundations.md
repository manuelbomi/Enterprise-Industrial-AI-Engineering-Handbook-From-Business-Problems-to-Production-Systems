# Mathematical foundations and engineering economics

Start with an action, not a model: schedule an inspection, quarantine a part for human review, replenish stock, or answer a technician's question. The model is only one component of a decision policy.

## 1. Drift and statistical process monitoring

Covariate shift changes P(X), prior shift changes P(Y), concept drift changes P(Y|X). A pressure distribution can shift because of seasonal loads, a new sensor, equipment age or data corruption. First check measurement and ingestion. Investigate by product, line, site, firmware and environmental regime.

For fixed bins i, reference share p_i = (n_i + e)/(N + ke), current share q_i = (m_i + e)/(M + ke), where n_i/m_i are counts, N/M totals, k number of bins, e a positive pseudocount. PSI = sum (q_i-p_i) ln(q_i/p_i), dimensionless. Example p=(.5,.3,.2), q=(.3,.3,.4): PSI approximately .241. Do not use .1/.25 as universal gates: estimate false alerts from stable seasons, sample size and multiple tests. Include a separate missing bucket; fix boundaries before watching the current population. In code under/overflow are included in the end bins; explicit out-of-contract measurements are quarantined upstream.

KS statistic D = max_x |F_ref(x)-F_current(x)| compares continuous empirical CDFs. If 70% of reference and 40% of current pressure values are below the same threshold, the difference there is .30; D is at least .30. Independence matters: samples from one vibration trace are not independent. Use grouped/blocked bootstrap or time-aware control charts for dependent data. For categorical distributions use total variation = .5 sum |p_i-q_i|; (.8,.2) vs (.6,.4) yields .2. Also check joint drift (classifier two-sample or MMD), but require a stable reference and enough data.

## 2. Label delay and performance

A seven-day pump prediction made day 100 cannot be evaluated on day 103. Even day 108 may have incomplete work-order closeouts. Track event time, horizon end, label availability, version, contract and decision id. Unknown or intervention-modified outcomes are not clean negatives. Label coverage = matured observations / eligible predictions; 960/1200 = 80%. Use a maturity watermark, compare the same population for every version and track reasons for censoring. Compare costs under the same intervention policy. For preventive maintenance, observed outcomes may be altered by inspection; design a prospective evaluation with domain experts.

Precision = TP/(TP+FP), recall = TP/(TP+FN). With TP=30, FP=10, FN=5, precision=.75 and recall=.857. PR average precision measures ranked positive retrieval; a constant predictor's expected AP resembles prevalence. ROC AUC is less informative alone under rare failures. Brier score = mean((p_i-y_i)^2), where p_i is a forecast probability and y_i is binary truth. For probabilities .8,.2 and outcomes 1,1, score=.34; smaller is better. Examine reliability diagrams, calibration slope/intercept and bin counts, not only global scores.

## 3. Business decision and thresholds

Cost = C_FP FP + C_FN FN, dollars. If errors cost $50 and $500 and counts are 10 and 5, cost=$3,000. In the simplest calibrated binary model where correct actions cost zero, alert when p >= C_FP/(C_FP+C_FN) = .0909. Real operations also have inspection costs for true positives, capacity, missed detection costs and varying severity. A constrained optimization (Volume 07) may select top expected net benefit with technician hours and parts constraints. Tune on validation; lock policy before test. Compare with age-based service, rules, existing enterprise vendor solution and do-nothing baselines.

For a paired uncertainty interval, resample independent assets (not individual overlapping rows), recompute candidate-minus-baseline cost on each sample and take quantiles; block by season/site where appropriate. A cost improvement in one test is not guaranteed savings. Plan minimum detectable effect and slice sample size up front. Audit costs, label delays and representativeness before escalation.

## 4. Availability, latency and error budgets

Availability S = successful eligible requests / eligible requests. At 99.9% target, monthly 100,000 eligible transactions permit 100 failures; 75 failures consumes 75% of the budget. Define whether timeouts, stale model, unavailable features and abstentions count as failures or different outcome modes. A service may have high uptime but poor model recall. Track prediction freshness, missingness, fallback and alerts alongside availability.

p95 latency is the 95th percentile of end-to-end request duration in milliseconds; p95 of 100ms means at least roughly 95% complete within 100ms, depending on quantile convention. Measure queueing, preprocessing, compute, postprocessing and network separately. Histograms approximate quantiles and cannot be averaged across replicas. For example, a short local JSON inference timing is not an industrial response deadline. Measure tails under representative concurrency and target hardware.

## 5. ROI, TCO and uncertainty

Illustration (not measured field savings): 400 avoided incidents/year × $500 = $200,000 gross; 1,000 extra inspections × $50 = $50,000; telemetry, platform, support and model oversight $60,000/year; net $90,000/year. Initial $180,000 implies two-year simple payback. With discount rate r=.10/year and three years of constant net cash flow, NPV = -180000 + sum from t=1 to 3 of 90000/(1+r)^t ≈ $43,817. ROI over three years without discount = (270000-180000)/180000=50%. At 200 avoided incidents, annual net becomes negative $10,000; test this scenario before funding. Do not count avoided failures twice if warranty and downtime overlap. Include data labeling, hardware refresh, security, vendor exit and on-call.

LLM cost per call = (input tokens × input price + output tokens × output price)/1,000,000, where prices are dollars per million tokens. Illustrative 500 input at $2 and 100 output at $8 costs $.0018; 1M comparable calls costs $1,800 before retrieval, retries and infrastructure. For deterministic inspection or numeric prediction, compare smaller algorithms before using LLMs.

[Return to Volume 12](README.md)
