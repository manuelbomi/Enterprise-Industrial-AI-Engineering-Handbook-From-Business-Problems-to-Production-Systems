# Volume 06 — Forecasting and probabilistic analytics
## From uncertain demand to better inventory and capacity decisions

Imagine your first day working with a service-parts planner. They ask, “How many hydraulic pump assemblies should we carry next quarter?” Some parts sell steadily, others sit untouched, and product launches change demand. Giving one number hides the risk of getting it wrong. Our job is to predict demand and its uncertainty where appropriate, then support an economically and operationally feasible decision. A forecast is not a purchase order.

Everything in this volume is independent, generic, synthetic and educational; nothing is an employer's sales history or a production-ready replenishment engine.

![Demand forecasting to inventory decision support](architecture.svg)

## 1. Work backward from the decision

| Industrial question | Forecast horizon | Baseline | Candidate upgrade | Business measure |
|---|---|---|---|---|
| How many service pumps to stock? | Units/month; 2-month lead + 1-month review | Trailing mean | Croston, SBA, TSB, hurdle paths, DeepAR | Fill rate, lost margin, carrying cost |
| How much seasonal equipment to build? | 6–12 months by family | Same month last year | Holt-Winters, SARIMA, Prophet, XGBoost, TFT | Capacity utilization, missed orders |
| How many weld shifts are needed? | Daily/shift-level arrivals | Last comparable shift | ETS, direct lag model; CP-SAT/MILP for schedule | Overtime, backlog, throughput |
| Which service electronics may be obsolete? | Monthly occurrence and size | Croston | TSB, installed-base lifecycle | Write-offs vs service obligation |
| How much energy should a plant contract? | Hourly/daily kWh | Seasonal profile | Regression, SARIMA, N-HiTS, TFT with known covariates | Peak tariff, imbalance charge |
| What demand will hit distribution centers? | SKU/location, supplier lead time | S&OP forecast | Global models, hierarchy, scenario simulation | Working capital, service |
| How many warranty claims will arrive? | Weekly counts and cost | Historical frequency | Count regression, DeepAR, frequency × severity | Reserve error, staffing |

An LLM can summarize authorized planner exceptions or retrieve part manuals; it should not invent numeric estimates. Use statistical/ML predictions for numerical evidence, optimization to recommend resource decisions, qualified people and deterministic controls for approvals. Causal questions such as “will a price change increase demand?” need experimental or causal design, not merely correlation ([Volume 01](../../chapters/01-statistics/advanced-labs.md)).

**Origin** means when a forecast is issued; history precedes it. **Horizon** means future steps; match it to the actual decision. A **point forecast** is one number (mean or median), while **predictive distribution** describes possible outcomes. A mean and median can differ greatly for sparse parts. Reconciliation aligns SKU, family and portfolio totals.

## 2. The dataset and availability contract

The [generator](data.py) creates 1,440 rows, 15 SKUs, 96 contiguous monthly observations from Jan 2019–Dec 2026, seed 42. Each segment has three SKUs. Dense rates grow, seasonal rates oscillate annually, intermittent parts have many zeros, lumpy parts have irregular and varying orders, declining occurrence mimics obsolescence. Counts come from Poisson/negative-binomial/occurrence mechanisms. Demand is unconstrained in the simulation, not censored shipped sales.

| Field | Meaning / unit | Availability |
|---|---|---|
| sku, segment | unique product ID, toy group | known prior to issue |
| period, date | sequential month index and month start | calendar known |
| demand_units | requested units, integer ≥0 | only after period completes |
| promotion_planned | binary plan | future-known by simulator assumption |

Real ERP fields include order events, event/ingestion timestamps, requested and shipped quantities, returns, stockout flags, inventory, open POs, lead-time receipts, activation/retirement, substitution, installation base, warranty policies, forecast and plan vintage. Reconstruct as-of histories, not revised final data. A missing record is not a zero. Stockouts censor shipments; never equate zero shipped sales with zero latent demand. Reconcile units, time zones, product keys, and missing periods. Cold-start and critical parts need analogs, installed-base information and planner review. The synthetic segment is a known attribute; production segmentation must use only prior observations.

Describe demand with ADI=T/N+ (months per positive event); T months and N+ number of positive months; e.g. 12/3=4 months. CV²=(s+/m+)² where s+ is positive-size sample SD and m+ positive-size mean (units); positive sizes 3,5,7 have SD 2, mean 5, CV²=.16. ADI undefined with no events, CV² undefined with fewer than two events. Segmentation thresholds are heuristics, not a rule for choosing the winning model.

![Synthetic demand patterns, Croston versus TSB decay, held-out forecast interval](diagnostics.svg)

## 3. Start with statistics

The [point forecasters](point.py) and [original lab](../../labs/forecasting.py) are independently executable.

| Method | How it works | Useful when | Limitation / alternative |
|---|---|---|---|
| Naïve | last observation | random-walk-like level | zeros, seasonality; seasonal naïve |
| Seasonal naïve | same season last year | stable annual cycle | lifecycle/calendar shifts |
| Historical mean | average previous values | stable level, sparse rate comparator | changing level |
| SES | exponentially weighted level | no strong trend or seasonality | trend; Holt |
| Holt / damped Holt | level and trend, optionally damp extrapolation | moderate growth/decline | abrupt regime shift |
| Holt-Winters / ETS | level, trend, seasonality; ETS state-space family also models error | repeating peaks | few cycles, irregular zeros; multiplicative terms need suitable positive data |
| SARIMA | autoregressive and moving-average lags, differencing, seasonal lags | structured residual autocorrelation | structural changes, short history; simpler ETS |
| Prophet | decomposable trend plus calendar/holiday/regressors | dense history with calendar effects | sparse series, unknown future regressors |
| Croston/SBA/TSB | estimate positive size and occurrence/spacing separately | intermittent replacement parts | exact event timing, cold start, physical order decisions |

### Level, trend and seasonality: equations and examples
SES: l_t = α y_t + (1−α) l_(t−1); forecast at every future step is l_t. Observed y_t and level l_t in monthly units, t month index, α dimensionless smoothing weight in (0,1]. Previous level 20, actual 30, α=.2 → 22 units/month. Higher α reacts faster but noisier.

Holt: l_t=α y_t+(1−α)(l_(t−1)+b_(t−1)); b_t=β(l_t−l_(t−1))+(1−β)b_(t−1). b is change in level per month, β dimensionless. Forecast l_t+h b_t for h months ahead. With previous l=20, b=2, y=26, α=β=.5 → level 24, trend 3, two-step forecast 30. Damped Holt replaces h by Σ_(i=1..h) φ^i, damping φ in (0,1), index i counts future months: with φ=.8, h=2 → 24+3(.8+.64)=28.32.

Additive Holt-Winters forecast = damped trend forecast + s_(season(t+h)), seasonal index s in units per month. The states are updated by smoothing new data: a season effect +5 means 33.32 in the example. Multiplicative seasonality scales level rather than adding an absolute seasonal effect. ETS considers error, trend and seasonal alternatives; AutoETS in the library benchmark chooses an error/trend/seasonal combination.

SARIMA(p,d,q)(P,D,Q)_m: regular AR order p, differencing d and moving-average error order q, uppercase analogous seasonal orders; m seasonal period (12 months). AR(1): y_t=c+a y_(t−1)+ε_t, intercept c, observation y, innovation ε monthly units; a dimensionless. c=4, a=.8, previous 30 → expected next 28. Stationarity requires |a|<1 in this AR(1). Differences between consecutive or same-season observations can remove certain trends; diagnose residuals. Sample SARIMA uses fixed (1,0,0)(1,0,0)_12 + intercept, detects nonconvergence and explicitly logs fallback.

Prophet additive components: y(t)=g(t)+s(t)+h(t)+r(t)+ε(t); trend g, seasonality s, holidays h, regressor effect r and error ε in units/month, calendar t. Example 40 trend +10 seasonal +0 holiday +5 promotion → 55 before error. The actual code uses annual seasonality and planned promotion, not holidays.

~~~python
from projects.forecasting.point import forecast
history = [20, 24, 29, 27, 21, 18] * 6
for name in ("naive", "seasonal_naive", "SES", "damped_Holt", "Holt_Winters", "SARIMA"):
    print(name, forecast(history, 6, name))
~~~

### Croston, SBA, TSB: irregular service-parts orders
Croston smooths z (positive size, units) and q (spacing in months) **only on positive demand**:
z_new=α y+(1−α)z_old; q_new=α τ+(1−α)q_old; predict z/q units/month. y is positive units, τ elapsed months since previous event, α smoothing weight. z=10, q=4, y=6, τ=2, α=.2 → 9.2/3.6≈2.556 units/month. During zeros the rate remains constant. SBA (Syntetos–Boylan approximation) multiplies this by 1−α/2 under usual assumptions to reduce bias → 2.30.

TSB (Teunter–Syntetos–Babai): p_t=(1−β)p_(t−1)+β I(y_t>0); I=1 if demand occurred else 0; p occurrence probability, β dimensionless smoothing weight. Update size z only on positive demand; predict p_t z. p=.25, z=10, β=.2 and zero actual → p=.2, 2 units/month; another zero → p=.16, 1.6 units/month. This decay helps fading parts, but missing/censored demand is not evidence of obsolescence.

~~~python
from projects.forecasting.point import intermittent
demand = [0,0,12,0,0,8,0,0,0,15,0,0]
for name in ("Croston", "SBA", "TSB"):
    print(name, intermittent(demand, 6, name))
    print("After more zero demand:", intermittent(demand + [0]*18, 6, name)[0])
~~~

Fixed example Croston=3.7375, SBA=3.36375. Libraries can differ in initialization. All-zero history returns 0 in the teaching lab, not permission to abandon critical or new parts. A monthly rate alone does not quantify probability of an order or a safety-stock quantile.

## 4. Machine learning and deep forecasting

Train a local model per SKU or a global model shared across SKUs. Global learning helps if demand mechanisms or useful features transfer; it can hurt rare products. Compare by demand segment and test cold start explicitly.

| Model / framework | Key idea | Use when | Avoid / alternatives |
|---|---|---|---|
| Global XGBoost | direct horizon prediction from lags, month, known plan and segment | nonlinear covariates, many series, tabular history | no joint distribution from point loss; Poisson GLM, LightGBM, CatBoost |
| GluonTS DeepAR | shared autoregressive RNN + probabilistic likelihood | many related count series, lead-time sample paths | recursion, distribution misspecification; hurdle/bootstraps |
| NeuralForecast N-HiTS | multiscale pooling, residual decomposition/interpolation | many related series, longer point horizons | training/tuning, sparse events; ETS, XGB, N-BEATS |
| PyTorch Forecasting TFT | static context, gating, variable selection, recurrent layers, temporal attention, quantiles | known-future covariates, rich panel | complex, crossing quantiles, no joint trajectories by default |
| StatsForecast / Darts | multi-model statistical and ML interfaces | standardized experiments | library APIs and capabilities differ |
| Prophet | decomposable trend/calendar model | interpretable dense calendar-driven forecasts | sparse series; simpler ETS |

[Direct XGBoost](global_ml.py) = 12 lags, mean/std windows, nonzero fraction, lead, target month sine/cosine, segment, known promotion. Build supervised rows only with mature labels before cutoff. One model predicts each horizon conditional on lead, not recursively feeding one-step forecasts. Poisson objective is λ−y log λ up to constants: λ predicted positive conditional mean, y actual count; y=3, λ=2 → 2−3 log 2≈−.079. Absolute sign is not significant because constants are omitted. Conditional mean is not a calibrated full distribution.

~~~python
from projects.forecasting.data import generate
from projects.forecasting.global_ml import design, score
panel = generate()
x, y, target_period = design(panel, cutoff=72)
assert target_period.max() < 72
rows, seconds = score(panel, [72])
print(rows[0])
~~~

Bottom-up point reconciliation: forecast two SKUs 5 and 7, family/portfolio total 12. Aggregation can cancel errors and hide individual failures; the lab measures both. Do not aggregate quantiles the same way.

### DeepAR
At each step a recurrent state summarizes past values and covariates, parameterizes a future distribution, and feeds a sampled value into the next step. For a count-valued negative binomial, mean μ and dispersion k>0 imply variance μ+μ²/k (units²). μ=10, k=5 → 30, vs Poisson variance 10. Joint trajectory probability factorizes into conditional step probabilities: if step-one outcome has probability .2 and step-two outcome conditional on step one has probability .3, path probability=.06. Sample many paths to capture within-series dependence, not automatically cross-SKU dependence. Negative binomial may not capture zero inflation or obsolescence. The actual GluonTS model fits three small CPU epochs and samples 200 six-step trajectories.

### N-HiTS
Neural Hierarchical Interpolation for Time Series Forecasting uses multi-rate input pooling and residual blocks that learn coarse-to-fine forecast pieces through interpolation. Example coarse level [10,10,10,10] plus residual variation [0,2,−1,1] yields [10,12,9,11] monthly units. This is intuition, not a literal weight trace. The model uses three small residual stacks, 24-month context, 60 CPU optimizer updates. MAE objective targets a conditional median rather than necessarily mean; use supported probabilistic objectives and evaluate calibration if needed.

### TFT
Temporal Fusion Transformer combines static descriptors, past observed demand, future-known calendar/promotion, variable selection and gating, LSTM processing, attention, quantile output. Input availability matters more than attention sophistication. Output [batch, six months, three quantiles]; example [4,8,15] is P10, P50 and P90 for one month (units). P90=15 means estimated 90th percentile, not 90% certainty of an order for exactly 15 units. Variable importance is not causal effect. Quantile crossings are measured; marginal quantiles alone do not encode cross-time dependence. The real lab changes unknown future-target placeholders from 0 to 999 and asserts identical predictions.

### Run actual frameworks and all core experiments

[Optional framework benchmark](library_benchmarks.py) contains six real, standalone commands and commented model implementations. StatsForecast runs AutoETS and Croston/SBA/TSB; Prophet and Darts dense/seasonal; neural models all 15 SKUs. Two fixed test origins (84,90) with matched seasonal naïve, no tuning on test. No cloud, GPU, downloaded weights or remote CI.

~~~bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2
python -m projects.forecasting.evaluation
python -m projects.forecasting.global_ml
python -m projects.forecasting.probabilistic
python -m projects.forecasting.inventory
python -m projects.forecasting.visual_examples --output outputs/forecast-diagnostics.svg
python -m pytest -q tests/test_forecasting_projects.py
deactivate

# Separate Python 3.12 environment: heavier forecasting frameworks.
python -m venv .venv-forecast
source .venv-forecast/bin/activate
# Tested Linux CPU wheel; select platform-appropriate official CPU build.
pip install 'torch==2.16.0+cpu' --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-forecasting.txt
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 NUMBA_NUM_THREADS=2
python -m projects.forecasting.library_benchmarks statsforecast
python -m projects.forecasting.library_benchmarks prophet
python -m projects.forecasting.library_benchmarks darts
python -m projects.forecasting.library_benchmarks nhits
python -m projects.forecasting.library_benchmarks deepar
python -m projects.forecasting.library_benchmarks tft
~~~

This is a tested Linux/Python version snapshot, not a cross-platform wheel guarantee. Use compatible release combinations on Windows/WSL/macOS. CUDA isn't required; use GPU only for an evidenced throughput benefit. Official framework docs: [StatsForecast](https://nixtlaverse.nixtla.io/statsforecast/), [Prophet](https://facebook.github.io/prophet/), [Darts](https://unit8co.github.io/darts/), [NeuralForecast](https://nixtlaverse.nixtla.io/neuralforecast/), [GluonTS](https://ts.gluon.ai/), [PyTorch Forecasting](https://pytorch-forecasting.readthedocs.io/). Original model papers: [DeepAR](https://arxiv.org/abs/1704.04110), [N-HiTS](https://arxiv.org/abs/2201.12886), [TFT](https://arxiv.org/abs/1912.09363).

## 5. Backtest as if you were the planner

Expand history at origins 48,54,60,66 (validation) and 72,78,84,90 (test); disjoint 6-month target blocks. Choose statistical method by validation MAE per segment and freeze before test. Refit on matured history at each origin. In production tune hyperparameters on inner folds, hold out groups to measure new-product generalization, test regime changes and plan vintages. Never pick a winner using the test data.

Metrics (actual y_i in units, predicted f_i, errors e_i=f_i−y_i, n forecast rows):
- MAE = Σ|e_i|/n, RMSE = sqrt(Σe_i²/n), units/month. Actual [10,0], predictions [8,3] → MAE 2.5, RMSE≈2.55.
- Bias = Σe_i/n → +.5 above (overforecast). Cancellation hides SKU-specific errors.
- WAPE = Σ|e_i|/Σ|y_i| =5/10=50%. Undefined with all-zero actuals; may exceed 100%. Avoid MAPE because it divides by each actual, including zeros.
- MASE = MAE / history-only naïve error scale; lag 1 or lag 12 for seasonal series. History [10,12,9] → scale (2+3)/2=2.5; MAE 2.5 → MASE 1. Zero scale undefined; record excluded rows. Lab computes per-row scaled errors before aggregating.

Report by horizon, SKU segment, location and value class. **Measured** on 360 synthetic forecasts: statistical policy WAPE 21.72%, global XGB 22.98%, seasonal naïve 26.83%. At portfolio level XGB WAPE 9.10%, naïve 8.95%. All three small neural experiments had worse MAE than matched naïve on their 180 rows. This is why we benchmark rather than automatically adopt deep learning. See [complete measured evidence](../../reports/volume-06-validation.md).

## 6. Uncertainty and lead-time demand

[Probabilistic lab](probabilistic.py): for dense/seasonal SKUs pool historical multi-period forecast residual blocks whose targets matured before origin. Sample whole vectors for dependence across horizons. Pooling assumes related residual scales/regimes. For sparse SKUs use a hurdle model: occurrence probability × positive size. If p=.2 and mean size 8, expected monthly demand 1.6 but most months zero. Estimate occurrence with recency smoothing and sample positive sizes empirically; independent future occurrences/sizes can miss clusters and seasonality. For real supply networks include lead-time uncertainty and correlations across SKUs.

A predictive quantile q_p has at least p probability mass at/below it. P10–P90 targets 80% marginal coverage if calibrated; discrete ties can yield overcoverage. Not a confidence interval for model parameters.
- Pinball = p(y−q) when y≥q, (1−p)(q−y) otherwise, actual y and forecast q in units; p dimensionless. p=.9, y=10, q=7 → 2.7; y=7, q=10 → .3.
- CRPS = E|X−y|−.5 E|X−X'|, X,X' independent draws in units, y actual. Lower better. Draws {0,2} equally likely, y=1: first term 1 and pairwise mean 1 → .5.
- Coverage = count inside interval/n (8 of 10=80%); width = average upper−lower (12−4=8 units). Wide intervals can give high coverage without informative predictions; score both.

~~~python
import numpy as np
from projects.forecasting.data import generate
from projects.forecasting.probabilistic import forecast_paths
paths = forecast_paths(generate(), "seasonal-01", origin=90, horizon=6, n_paths=800)
print(np.quantile(paths, [.1,.5,.9], axis=0))
print("Three-month P90:", np.quantile(paths[:,:3].sum(axis=1), .9))
~~~

Do not sum marginal P90s. Equally likely paths (10,0) and (0,10): monthly empirical interpolated P90s sum to 18 but every path total is 10. Evaluate protection-period totals directly. Dense baseline coverage is only 70.8% vs 80% nominal; sparse marginal coverage often exceeds nominal while aggregate coverage is lower. Improve data and calibrate on rolling validation; conformal methods require assumptions about exchangeability/regimes. Never promise calibrated uncertainty without evidence.

## 7. Turn forecasts into money-aware decisions

Periodic review interval R months, deterministic lead L months. Target S units protects L+R months. Inventory position I=on-hand+open pipeline (minus backlog in a backlog system). Order Q=max(0,ceil(S)−I). S=25, on-hand 8, pipeline 5 → order 12 arriving after L months. Use mean or joint path quantile, then consider cash, MOQ/lot size, capacity, criticality, substitution. In a single-period simplified newsvendor problem the target fractile = C_u/(C_u+C_o) where C_u underage and C_o overage costs $/unit. $40 vs $10 → .8. This is not generally optimal for a repeated system, fixed orders, variable lead or hard constraints.

[Inventory simulator](inventory.py): arrivals → order → realize demand each month; 2-month lead, 1-month review, lost sales not backlog, shared initial inventory. Cost C=2H+40U+12O with H ending inventory unit-months, U unmet units, O order count, coefficients $2/$40/$12 respectively. H=10,U=3,O=2 → $164. Fill rate sold/demand (90/100=90%), review-period stockout-free rate is different (8/10=80%).
Select q70/q85/q95 of 3-month joint demand using validation months 60–71; test 72–95 separately vs trailing mean. Baseline synthetic test cost $38,336, fill 87.97%; locked q85 cost $20,978, fill 96.49%. Difference $17,358 modeled over 24 months/15 SKUs. q95 happened to score better on test; don't change the locked policy on that basis. Terminal inventory/pipeline differ. No purchase price/capital or terminal valuation, capacity, variable lead-time, backlog, aging or multi-echelon. No real-world ROI claim.

Hypothetical ROI worksheet: annual avoidable lost margin $60k + holding reduction $20k − operating cost $24k = $56k operating benefit. One-time setup $40k → first-year net benefit $16k, simple first-year ROI $16k/$40k=40% (denominator initial investment; define it with finance). Sensitivity to demand, adoption, marginal profit, service cost, capital, expiry and integration. Compare pilot vs counterfactual, include vendor/TCO and avoid counting the same benefits twice.

## 8. Deployment, operations and governance

| Scenario | Architecture | Trade-off |
|---|---|---|
| Monthly 10k-SKU planning | SQL/Spark as-of snapshot → scheduled CPU StatsForecast/XGB → forecast table | cheap batch, partition/handle failed SKUs |
| Large shared neural panel | managed or self-hosted GPU training only if beneficial → MLflow registry → scheduled batched inference | cross-SKU training, higher TCO |
| Remote branch | approved cached baseline with expiry → central planning after reconnect | no stale unmarked orders; edge GPU normally unnecessary |
| Fast-moving warehouse | event-time streams → Flink/Spark aggregates → exception forecast + periodic reconciliation | streaming only if latency improves decisions |
| Vendor-managed planning | exportable vintages/intervals, SLA, security, shadow backtest | compare build/buy/partner, portability and TCO |

Version every forecast row: SKU/location, origin UTC, cutoff, target period/lead, unit, mean/quantiles or path-set ID, model/data version, plan vintage, generated time, quality/calibration status, fallback reason, expiry. Idempotency key includes SKU/location, origin and model/policy version. Separate realized outcomes joined after maturity. Use RBAC on data/artifacts, encrypted transport/storage, no customer info or credentials in artifacts. Forecast service has no purchase authorization; planner approves proposed order in ERP workflow, records overrides. Critical service parts require independent minimum/availability review, not solely a probability.

Monitor freshness, missing/negative rows, late data, plan revisions, demand frequency shifts, WAPE/bias/MASE, coverage/width by horizon, lead-time totals, fill rate, stockouts, inventory cash, cost, and overrides. Compare on matching windows. Alert on stale or invalid data: use last approved *applicable* baseline/model with explicit degraded status or freeze proposals and send to planner. Define escalation, ownership, expiry and rollback. Retrain using mature labels and validate against approved baseline before promotion. A monthly batch usually does not need live inference endpoints. Follow [optimization](../../chapters/07-optimization/README.md), [data engineering](../../chapters/10-data-platform/README.md), [deployment](../../chapters/11-deployment/README.md), [MLOps](../../chapters/12-mlops/README.md).

## 9. Troubleshooting and worked practice

| Symptom | Diagnosis and response |
|---|---|
| Unbelievably accurate | leakage, plan vintage, late-ingested labels; mutate future targets |
| Undefined MAPE / huge WAPE | zeros/denominator; MAE, service and occurrence/size metrics |
| New critical part forecast zero | missing/censored history; analog, installed base, planner review |
| SARIMA fails | insufficient history, stationarity, complex order; explicit baseline fallback |
| DeepAR intervals too wide | distribution and scale mismatch; width/CRPS/coverage by segment |
| TFT trained on actual future promotion | restore known plan snapshots, validate decoder |
| Crossed quantiles | record crossing; calibrate monotonically on validation |
| Aggregate disagrees | reconcile means bottom-up, aggregate joint paths |
| Better WAPE but worse cost | optimize actual decision with asymmetric costs/service constraints |
| Library/CUDA errors | isolated CPU environment, pinned version combinations, no silent substitution |

1. Part sells eight units every four months: steady rate 2/month; TSB decays following zero observations, Croston stays fixed until event. No physical order recommendation yet.
2. Actual [0,0,0], predicted [1,2,3]: MAE=2; WAPE/MAPE undefined. Consider false-positive inventory cost.
3. At cutoff 72, training origin 70 and h=6 target period 75: not matured; exclude. Run leakage mutation test.
4. Marginal P90s [10,10] don't guarantee joint P90=20. Use joint paths and supplier lead scenarios.
5. Increase holding cost from $2 to $6 in simulator. Higher overage penalty often favors less stock; test on validation with service constraints, not guaranteed due to fixed orders.
6. Which model wins? Compare same folds, segments, economics and operating complexity. If a large TFT underperforms a simple statistical policy, deploy the adequate baseline.
7. New part without history: installed-base × service rate, analog part group, uncertainty, approved service minimum; flag cold start and review.

## 10. Evidence and what remains

Executed: rolling statistical and XGB, actual StatsForecast, Prophet, Darts, NeuralForecast N-HiTS, GluonTS DeepAR, PyTorch Forecasting TFT, uncertainty scoring, coherent bottom-up points and stock-policy simulation. All are small synthetic CPU experiments, not tuned leaderboards or field results. Remaining: approved real ERP and stockout-censoring adapter, larger global panels and covariates, calibration and inner tuning, probabilistic hierarchy, variable supplier lead times, multi-echelon inventory and constraints (Volume 07), operational ERP/registry integration, field service and ROI pilot. See [local report](../../reports/volume-06-validation.md), [roadmap](../../ROADMAP.md) and [coverage matrix](../../COVERAGE_MATRIX.md).
