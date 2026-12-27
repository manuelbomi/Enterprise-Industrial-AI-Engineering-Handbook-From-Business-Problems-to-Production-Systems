# Volume 02 — Traditional machine learning for industrial decisions

Imagine a maintenance manager asks whether a pump will fail, while finance asks how much a repair will cost. These are different mathematical questions. A classifier predicts an event; a regressor estimates a number. Neither requires an LLM.

![Reference architecture](../../images/02-structured-ml.svg)

## Start here

Install the root requirements. Run the original six demonstrations with `python -m labs.structured`, or the expanded comparison with `python -m labs.structured_study --case pump_failure`. Omit the case argument to run all six. The expanded study compares a naïve baseline, a linear model and the primary algorithm using the same train/validation/test rows. It prints JSON metrics and training time. All inputs are synthetic; no external service is needed.

## Foundations

Supervised learning fits a function f(x) from known examples (features x, target y). Unsupervised learning searches for structure without labels, such as clustering operating modes or detecting unusual sensor readings. Neither establishes causation by itself.

- Linear regression minimizes squared residuals; ridge adds lambda times the squared coefficient norm to reduce overfitting.
- Logistic regression models log(p/(1-p)) = b + sum(w_i x_i). The sigmoid converts log-odds to a number between zero and one. A coefficient of 0.7 corresponds to an odds multiplier exp(0.7) ≈ 2.01 for a one-unit feature increase, holding other features fixed.
- A decision tree recursively partitions observations to reduce impurity or squared error. Random forests average independently randomized trees (bagging); boosting adds trees sequentially to reduce the current loss.
- XGBoost uses gradient and curvature information with regularization; LightGBM uses histogram-based splitting and typically leaf-wise growth; CatBoost uses ordered boosting and categorical handling. These are not interchangeable guarantees of accuracy.
- GAMs sum smooth feature effects; useful when nonlinear but interpretable relationships matter. Survival models handle time-to-event and censoring. Isolation Forest and autoencoders address unusual patterns rather than directly predicting known failure labels.

## Volume 2 project roadmap

| Project | Primary algorithm | Business application |
|---|---|---|
| Hydraulic pump failure prediction | XGBoost | Predictive maintenance |
| Warranty claim cost estimation | CatBoost | Lifecycle services |
| Supplier delivery delay prediction | Random Forest | Supply chain |
| Equipment resale valuation | LightGBM | Aftermarket services |
| Customer purchase propensity | Logistic regression | Sales and revenue growth |
| Manufacturing scrap prediction | XGBoost | Manufacturing quality |

All six independent synthetic projects are now runnable and locally executed. Open the [project learning guide](../../projects/structured_ml/README.md) for the code, explanations, architecture diagrams, tradeoffs and exercises. The [local validation report](../../reports/volume-01-02-validation.md) shows observed test metrics and limitations. The shared older independent-row demos remain useful for comparison. No production deployment is implied.

## Six practical case studies

| Case / command suffix | Target and decision | Primary model | Alternatives |
|---|---|---|---|
| pump_failure | Failure event; review maintenance | XGBoost | Logistic, RF, survival, LSTM |
| warranty_cost | Repair dollars; reserve estimate | CatBoost | Median by component, ridge, quantile regression |
| supplier_delay | Late delivery; expedite review | Random Forest | Logistic, boosted trees, survival |
| resale_value | Sale price; appraisal | LightGBM | Comparable sales, hedonic regression |
| purchase_propensity | Purchase event; prioritize outreach | Logistic regression | Boosted trees, uplift modeling |
| scrap_risk | Defect event; additional inspection | XGBoost | SPC, DOE, vision, logistic |

### 1. Hydraulic pump failure

Features: operating hours, temperature, pressure, vibration, flow, filter pressure, service age and load. The original generator uses a sigmoid of selected features to simulate a binary outcome; it does **not** simulate actual failure timestamps or a seven-day horizon. In production define the label as failure in the next seven days and only use telemetry available at the scoring timestamp. Right-censored observations require follow-up or survival analysis.

Example: pressure falls while temperature and vibration rise. A tree can learn nonlinear interactions, but cannot prove cavitation. Compare with engineering rules and FFT features. Route high scores to maintenance review; never override independent safety controls.

### 2. Warranty cost

Features include component, vehicle family, region, failure type, labor rate and estimated hours. CatBoost handles categories directly. The synthetic target combines component price, estimated labor and noise. Actual paid invoice amounts and final repair hours are leakage if unavailable at claim intake. Compare against component medians and ridge. Report MAE in dollars; use quantile models for reserves and uncertainty. Expected fleet liability = probability of claim × expected cost conditional on claim.

### 3. Supplier delivery

Use historical on-time rate, delay history, utilization, promised lead time and open orders as known at purchase-order release. Random Forest reduces variance by averaging trees; large forests cost memory and inference time. Do not include actual delivery date as a feature. Compare calibrated logistic and boosted trees. A hypothetical expedite action with 80% delay risk, $25,000 avoidable loss, 60% effectiveness and $3,000 expense yields 0.8 × 25,000 × 0.6 − 3,000 = $9,000 expected net benefit.

### 4. Equipment resale

Use age, operating hours, condition, original price, service compliance and market demand. LightGBM captures nonlinear depreciation and interactions, but trees extrapolate poorly beyond observed equipment ages. Compare with comparable transactions and a depreciation curve. Report MAE and segment-specific error; validate on later sale dates and unseen equipment families. Never use future sale price or post-sale condition.

### 5. Purchase propensity

Use historical quotes, visits, fleet size and service history, with consent and access controls. Standardize numeric features before fitting logistic regression. A high probability of purchase is not evidence that outreach caused the purchase; use randomized outreach and uplift models to measure incremental value. Evaluate calibration and precision at the sales team's capacity; audit fairness and avoid sensitive proxies.

### 6. Manufacturing scrap

Use current, voltage, travel speed, gas flow, thickness, preheat, humidity and machine age. The generator computes illustrative heat input = efficiency × voltage × current × 60 / (1000 × speed in mm/min), in kJ/mm. XGBoost can model interactions; SPC and controlled DOE may be better for root-cause identification. Combine with calibrated vision inspection where needed. A model score never replaces engineering acceptance specifications or safety interlocks.

## Evaluation and policy selection

The expanded code in [structured_study.py](../../labs/structured_study.py) separates 60% training, 20% validation and 20% test. The random split is appropriate **only** for independent synthetic rows. In production split by time and asset, purge overlapping label horizons, and fit all preprocessing on training only.

For classifiers: average precision measures ranking under imbalance; ROC AUC measures ranking across thresholds; Brier score averages squared probability error (lower is better). Precision = TP/(TP+FP); recall = TP/(TP+FN). Choose an alert threshold on validation, never on test. The lab uses illustrative false-positive cost $50 and false-negative cost $500 for every classification case solely to demonstrate policy mechanics. Replace these with case-specific costs and include true-positive intervention expense, capacity and effectiveness. Brier is not a complete calibration assessment: plot reliability curves and fit sigmoid or isotonic calibration on a separate calibration set when needed.

For regressors: MAE = mean(abs(y − prediction)); RMSE = sqrt(mean((y − prediction)^2)). RMSE penalizes large errors more. Compare models on the same held-out data. Tune on training folds or validation, not the final test. The original shared study uses fixed hyperparameters. The independent supplier project additionally demonstrates tuning inside the outer training period, with distinct calibration, policy, and test periods.

## Production pattern

Source systems → timestamped validated features → model training and independent evaluation → approved registry artifact → batch/API/edge inference → decision policy → authorized business owner → outcome feedback.

Use SQL point-in-time joins; for each observation select the latest feature record with feature_timestamp <= decision_timestamp. Preserve schema, units, model version and score timestamp. Log MLflow parameters, dataset identifiers, metrics and artifact hashes. Package a FastAPI endpoint in Docker with a strict input schema, authentication, resource limits and health checks; batch score procurement and sales, use low-latency inference for inspection only when justified. Monitor missingness, feature drift, delayed labels, calibration, alert volume, latency and realized intervention outcomes. Roll back to a validated model or manual process when contracts fail. Do not deserialize untrusted model artifacts.

SHAP can explain model contributions, not causality; compare local explanations with engineering knowledge. The independent pump project demonstrates XGBoost TreeSHAP raw-margin reconstruction. The scrap project includes a locally executed native-model artifact round trip and strict numeric batch-input check (not a served API). Optional deployment recipes require versioned dependencies and integration validation.

## Exercises and answers

1. Why is a constant prior useful? It shows whether a model improves on knowing only event prevalence.
2. Why not choose the threshold on test? It leaks evaluation outcomes into policy selection.
3. Why can high ROC AUC coexist with low precision? Rare events create many opportunities for false positives.
4. Why compare CatBoost with ridge? A simpler model may be cheaper and sufficient.
5. What if a supplier changes its factory? Treat it as domain shift; monitor and revalidate before trusting scores.
6. What if the model recommends an unsafe welding adjustment? Reject it; engineering constraints and authorized controls take precedence.

## Troubleshooting and next work

Unexpectedly high accuracy: inspect target leakage and duplicates. Poor precision: check prevalence and threshold. Unknown categories: verify schema and use an explicit unknown policy. Slow inference: measure warm/cold latency before changing runtimes. Negative price predictions: validate domain and consider constrained targets. No measured field ROI is claimed. The independent cases now include synthetic time-aware evaluation, calibration in three classification cases, conformal warranty interval expansion, training-only supplier tuning, a TreeSHAP example and a local artifact round trip. Real datasets, service/container/registry integration, event-level pump economics and wider tuning remain follow-up work.

[Return to handbook](../../README.md)
