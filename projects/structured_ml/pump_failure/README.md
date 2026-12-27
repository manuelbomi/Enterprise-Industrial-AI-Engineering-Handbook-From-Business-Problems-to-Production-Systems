# Hydraulic pump failure — XGBoost

Imagine you are asked to make a better business decision using historical records. Start with a simple baseline, not the most complicated model.

## Data and target

Inputs: hours, temperature (°C), pressure (bar), vibration (illustrative units), flow (L/min), filter pressure (bar), days since service, load (%).

The generator increases log-odds with temperature, vibration and age, and decreases them with pressure. These are invented relationships, not diagnostic rules. All rows are synthetic and independent; units not specified in the original generator are illustrative. No field accuracy is implied.

## Run the experiment

From the repository root:

```bash
python -m projects.structured_ml.pump_failure.run
```

The script loads only this case from the existing generator, separates training, validation and test rows, compares a naïve baseline and a linear model with XGBoost, and prints metrics. Read [the shared evaluation implementation](../../../labs/structured_study.py) for the exact mathematics and comments. For classification, AP measures ranking and Brier measures squared probability error; for regression, MAE is average absolute error in dollars. The validation threshold uses illustrative costs, not a production policy.

## Decision and alternatives

A maintenance engineer reviews an alert; compare with logistic regression and engineering limits. Real labels require seven-day follow-up and asset-aware splits.

## Business economics

8000*.6*.8-250 = $3,590 expected net benefit per alert under assumed 80% calibrated risk, 60% prevention and $250 intervention cost.

## Deployment and troubleshooting

Validate feature names, units, timestamps and missing values before inference. Store the model version and decision timestamp. Monitor delayed outcomes, drift and errors by segment. Route invalid inputs to manual review. If scores look implausibly good, check leakage and duplicates. If performance deteriorates, compare with the baseline before retraining. Keep independent safety controls outside the model.

## Exercise

Run with a different sample size, compare baseline and primary metrics, and explain whether the added complexity is justified. Do not tune on the test set. For real data replace random splits with chronological and grouped splits.
