# Six industrial machine-learning projects

Maybe you already know model.fit() and model.predict(). This volume asks what
happens **before** and **after** that call. Each case has its own generator,
feature allowlist, model, business decision and independently runnable module.

| Project | Method | Run from repository root |
|---|---|---|
| [Hydraulic pump failure](pump_failure/README.md) | XGBoost | `python -m projects.structured_ml.pump_failure.run` |
| [Warranty cost](warranty_cost/README.md) | CatBoost | `python -m projects.structured_ml.warranty_cost.run` |
| [Supplier delay](supplier_delay/README.md) | Random Forest | `python -m projects.structured_ml.supplier_delay.run` |
| [Equipment resale](resale_value/README.md) | LightGBM | `python -m projects.structured_ml.resale_value.run` |
| [Purchase propensity](purchase_propensity/README.md) | Logistic regression | `python -m projects.structured_ml.purchase_propensity.run` |
| [Manufacturing scrap](scrap_risk/README.md) | XGBoost | `python -m projects.structured_ml.scrap_risk.run` |

Install the root requirements first. The six commands have no paid accounts,
network services, model downloads or customer data requirements after dependency
installation. [Local validation report](../../reports/volume-01-02-validation.md).

![Reference architecture](../../images/02-structured-ml.svg)

## Read the shared utilities without getting lost

[common.py](common.py) is an ordinary module, not a platform dependency. The
four newest projects share the evaluation infrastructure rather than repeating
identical metrics code. Pump and warranty have distinct evaluation designs.

- **Feature allowlist:** only explicitly named numeric predictors; reject NaN
  and invalid type. Production requires ranges, units and data lineage too.
- **Chronological splits:** fit model on first 50% of unique observation days,
  calibrate on next 15%, choose policy on next 15%, test on last 20%, dropping
  days before boundaries for outcome maturity. The synthetic maturity gap is
  an assumption, not a demonstrated real receipt/settlement contract.
- **Calibration:** for a score p, log-odds = ln(p/(1-p)). Fit a logistic
  function to these log-odds using separate observations. For p=.8, log-odds
  is 1.386. Brier score = average((p-y)^2); when y=1 and p=.8 the squared
  error is .04. Review reliability bins, ideally with uncertainty around
  observed rates; calibration may worsen under drift or sampling noise.
- **Decision:** expected net value of acting = p × avoidable loss × assumed
  effectiveness − action cost. This is not a causal estimator; efficacy
  must be measured. Consider capacity, cooldowns, inventory and safety.
  Use validation to select the threshold, including a no-action option.
  The reported test value is a hypothetical calculation on synthetic labels.
- **Evaluation:** AP, ROC-AUC, precision, recall, Brier, confusion matrix,
  alert counts and regression MAE/RMSE. Keep independent holdouts; never
  choose the best model after repeatedly inspecting the test. Simple
  baselines may win; model complexity is not the goal.
- **Production interface:** batch score from a point-in-time feature view
  and produce entity ID, observation timestamp, model version, probability
  or estimate, uncertainty and recommendation. Do not include target or
  future features. Review job failure, schema change, duplicate ID, missing
  input, service outages and model drift. Route invalid input to manual
  review; never replace independently validated physical safety controls.

## How the algorithms differ mathematically

| Method | What it learns | Advantages | Limits / alternatives |
|---|---|---|---|
| Logistic regression | log-odds = intercept + sum(weight × feature); fit penalized log loss | Fast CPU; coefficients, strong baseline | Linear in features; interactions require work; GAM or trees |
| Random Forest | Bootstrap tree ensemble, average class probabilities | Robust nonlinear splits, little scaling needed | Memory, latency, poorly calibrated leaf fractions; logistic/boosting |
| XGBoost | Add trees to minimize loss + tree complexity penalty using first/second derivatives | Interactions, missing-value support, flexible objectives | Tuning, extrapolation, interpretation; RF/logistic/survival |
| CatBoost | Ordered target statistics / boosting for categories | Categorical data and quantile objectives | Runtime, high-cardinality drift, cannot infer unknown category causality; GLM/ridge |
| LightGBM | Histogram splits, leaf-wise boosting with constraints | Efficient large tabular problems | Overfitting small data, tree extrapolation; depreciation curve/ridge |

For logistic z=0.7, sigmoid(z)=0.668; a unit feature increase with
coefficient 0.7 multiplies odds by exp(.7)=2.01, holding other features
fixed. Log loss = -[y log(p)+(1-y) log(1-p)]; for a positive outcome,
predicting .9 costs .105 versus 2.303 for .1. A forest with three
tree probabilities (.2,.4,.9) averages .5. Boosting instead augments
the current score sequentially; for a log-odds score of .4 and
tree contribution .3 the new score is .7 (before any learning-rate adjustment).
For XGBoost logistic objective, gradient is p-y and curvature is p(1-p);
at p=.8 and y=1 they are -.2 and .16. An isolated leaf with sums G=-.2,
H=.16 and L2 regularization λ=1 has optimal score -G/(H+λ)=.172,
before shrinkage. These are simplified illustrations, not a replacement
for framework-specific objectives and hyperparameter documentation.

## Exercises — with expected reasoning

1. Re-run with an additional missing column. It should fail its contract;
   do not silently replace all missing inputs with zero.
2. Set action expense very high. The validation policy may prefer no alerts.
3. Compare logistic and XGBoost on the pump. If logistic has higher AP,
   choose it unless other verified operational requirements justify more complexity.
4. Raw TreeSHAP contributions in the pump code sum to log-odds margin,
   not probability. They are model explanations, not experimental effects.
5. Real pump alerts overlap. Define event-level recall with a pre-failure
   window, deduplication and technician cooldown before calculating ROI.
6. A perfectly accurate propensity model can have zero outreach uplift.
   Design an eligible-customer randomized pilot and estimate incremental
   conversion and margin, not just purchases of targeted customers.

## Deployment boundaries and next work

The default examples are verified offline experiments, not deployed API or
registry services. The supplier project includes inner training-fold tuning; scrap includes a tested local native artifact round trip. Next steps include broader tuning, event-level alert policy simulation, real data contract adapters, authenticated
FastAPI/Docker, MLflow registry promotion, persistence format checks, optional
ONNX compatibility, and monitoring with late-arriving labels. Use the later
deployment/MLOps volumes for the platform components. No GitHub Actions
are required, and no enterprise safety or financial certification is claimed.
