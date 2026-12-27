# Warranty claim cost — CatBoost

Imagine you are asked to make a better business decision using historical records. Start with a simple baseline, not the most complicated model.

## Data and target

Inputs: vehicle, component, failure, region, age (years), hours, labor rate ($/hour), estimated labor (hours).

The target adds component cost, labor rate times estimated hours, age and random noise. Categorical inputs are passed directly to CatBoost. All rows are synthetic and independent; units not specified in the original generator are illustrative. No field accuracy is implied.

## Run the experiment

From the repository root:

```bash
python -m projects.structured_ml.warranty_cost.run
```

The script loads only this case from the existing generator, separates training, validation and test rows, compares a naïve baseline and a linear model with CatBoost, and prints metrics. Read [the shared evaluation implementation](../../../labs/structured_study.py) for the exact mathematics and comments. For classification, AP measures ranking and Brier measures squared probability error; for regression, MAE is average absolute error in dollars. The validation threshold uses illustrative costs, not a production policy.

## Decision and alternatives

Finance estimates reserves; compare with median by component and ridge. Final invoice and actual repair hours must not enter intake features.

## Business economics

A $500 reduction in absolute error is not $500 saved; evaluate reserve adequacy and actual service decisions separately.

## Deployment and troubleshooting

Validate feature names, units, timestamps and missing values before inference. Store the model version and decision timestamp. Monitor delayed outcomes, drift and errors by segment. Route invalid inputs to manual review. If scores look implausibly good, check leakage and duplicates. If performance deteriorates, compare with the baseline before retraining. Keep independent safety controls outside the model.

## Exercise

Run with a different sample size, compare baseline and primary metrics, and explain whether the added complexity is justified. Do not tune on the test set. For real data replace random splits with chronological and grouped splits.
