# Warranty claim cost estimation — CatBoost

A service organization needs a defensible reserve when a claim arrives, before the final invoice exists. Predict cost conditional on a claim, not the probability of a claim.

## Data and architecture

![Warranty workflow](architecture.svg)

Intake records → feature validation → categorical model → cost quantiles → finance review → settlement monitoring.

The synthetic generator includes component, region, vehicle, age (years), estimated repair hours and labor rate (dollars/hour). The target combines component cost, labor, age and random noise. Actual invoice and final labor hours are forbidden intake predictors. All observations are artificial independent claims.

## Mathematics

MAE = sum of absolute prediction errors divided by number of claims. Predictions $900 and $1200 for actual costs $1000 and $1000 give MAE $150.

Quantile loss for residual r = actual minus prediction is q*r when r >= 0 and (q-1)*r otherwise. For q=0.9, underestimating by $100 costs 90 loss units; overestimating by $100 costs 10. CatBoost fits separate quantile models with categorical features. The median is useful for absolute error, but expected aggregate reserves may require a conditional mean and actuarial review.

P10/P90 describe a nominal 80% predictive interval, not a confidence interval on the mean. Check empirical coverage and crossing; separately fitted quantiles can cross. Do not silently treat raw intervals as calibrated.

## Run

    python -m projects.structured_ml.warranty_cost.run

Compare with a component median baseline. The script prints MAE, signed mean error, quantile loss, interval coverage, crossing frequency and interval width. It uses separate 4,200 training, 900 calibration and 900 test claims, with a component-median comparator and conditional-mean CatBoost model.

## Business application

For 1000 assets with 5% claim probability and $4000 conditional mean claim cost, expected claims cost is $200,000. This is a hypothetical calculation, not savings. Claim frequency, severity, dependence and inflation require separate modeling. A reduction in MAE is not automatically a reduction in warranty expense.

## Deployment and alternatives

Use ridge with one-hot encoding or a generalized linear model as interpretable alternatives. For real claims, use time-aware splits, settlement maturity and group by vehicle. Validate currency, units and feature availability. Serve versioned predictions to finance; monitor segment errors, interval coverage and cost inflation. Fall back to component reserve rules. Keep human authorization for reserve changes.

The conformal interval uses calibration residuals s=max(0, lower-y, y-upper),
where s is in USD. Sort them and select the ceil((n+1)×0.8)-th value
for an 80% interval, then expand both ends by that radius. For four
calibration scores [0,1,2,3] and target coverage 80%, rank=4 and radius
=$3. Quantiles are sorted before this operation and the lower endpoint
is clipped to zero because claim amounts are nonnegative. Exchangeability
is necessary for the marginal finite-sample guarantee; it does not imply
per-component coverage or preserved coverage after claim inflation.

Exercise: compare coverage by component and investigate crossing; if the
engine category falls below target, examine small sample uncertainty, costs,
and separate calibration data before revisiting the model.

Status: locally executed; [measured report](../../../reports/volume-01-02-validation.md).
Real chronological settlement-aware validation remains future work.
