# Equipment resale value — LightGBM

Imagine you are asked to make a better business decision using historical records. Start with a simple baseline, not the most complicated model.

## Data and target

Inputs: original price ($), age (years), hours, condition score, maintenance fraction, repairs, demand index.

Exponential depreciation is multiplied by condition, maintenance and demand, then adjusted for repairs and noise. All rows are synthetic and independent; units not specified in the original generator are illustrative. No field accuracy is implied.

## Run the experiment

From the repository root:

```bash
python -m projects.structured_ml.resale_value.run
```

The script loads only this case from the existing generator, separates training, validation and test rows, compares a naïve baseline and a linear model with LightGBM, and prints metrics. Read [the shared evaluation implementation](../../../labs/structured_study.py) for the exact mathematics and comments. For classification, AP measures ranking and Brier measures squared probability error; for regression, MAE is average absolute error in dollars. The validation threshold uses illustrative costs, not a production policy.

## Decision and alternatives

Appraisers review estimates; compare depreciation curves and comparable sales. Trees extrapolate poorly to unseen ages.

## Business economics

Track realized margin and appraisal error separately; lower MAE alone does not prove higher margin.

## Deployment and troubleshooting

Validate feature names, units, timestamps and missing values before inference. Store the model version and decision timestamp. Monitor delayed outcomes, drift and errors by segment. Route invalid inputs to manual review. If scores look implausibly good, check leakage and duplicates. If performance deteriorates, compare with the baseline before retraining. Keep independent safety controls outside the model.

## Exercise

Run with a different sample size, compare baseline and primary metrics, and explain whether the added complexity is justified. Do not tune on the test set. For real data replace random splits with chronological and grouped splits.
