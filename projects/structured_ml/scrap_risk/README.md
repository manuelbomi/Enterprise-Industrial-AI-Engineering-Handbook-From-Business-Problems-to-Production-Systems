# Manufacturing scrap — XGBoost

Imagine you are asked to make a better business decision using historical records. Start with a simple baseline, not the most complicated model.

## Data and target

Inputs: current (A), voltage (V), speed (mm/min), gas flow, thickness, preheat, humidity, hours, heat input (kJ/mm).

Heat input = 0.8 × voltage × current × 60 / (1000 × speed). Synthetic risk increases away from an invented nominal value. All rows are synthetic and independent; units not specified in the original generator are illustrative. No field accuracy is implied.

## Run the experiment

From the repository root:

```bash
python -m projects.structured_ml.scrap_risk.run
```

The script loads only this case from the existing generator, separates training, validation and test rows, compares a naïve baseline and a linear model with XGBoost, and prints metrics. Read [the shared evaluation implementation](../../../labs/structured_study.py) for the exact mathematics and comments. For classification, AP measures ranking and Brier measures squared probability error; for regression, MAE is average absolute error in dollars. The validation threshold uses illustrative costs, not a production policy.

## Decision and alternatives

Quality reviews additional inspection; compare SPC, DOE and vision. Never treat synthetic settings as approved welding parameters.

## Business economics

500,000 units × 4% scrap × 30% relative reduction × $150 − $250,000 = $650,000 hypothetical annual net value.

## Deployment and troubleshooting

Validate feature names, units, timestamps and missing values before inference. Store the model version and decision timestamp. Monitor delayed outcomes, drift and errors by segment. Route invalid inputs to manual review. If scores look implausibly good, check leakage and duplicates. If performance deteriorates, compare with the baseline before retraining. Keep independent safety controls outside the model.

## Exercise

Run with a different sample size, compare baseline and primary metrics, and explain whether the added complexity is justified. Do not tune on the test set. For real data replace random splits with chronological and grouped splits.
