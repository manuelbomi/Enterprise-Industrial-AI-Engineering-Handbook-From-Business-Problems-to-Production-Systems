# Structured machine learning

Predict an event or a number from a table.

## What you will learn

XGBoost, CatBoost, LightGBM, Random Forest, logistic regression, linear regression, GAM, survival analysis, SHAP, calibration.

## When to use it

Start with a simple baseline. CatBoost handles categorical records; LightGBM scales histogram-based trees; random forests bag trees; boosting adds trees sequentially. Logistic regression models linear log-odds. Use AP, ROC AUC, Brier, MAE and RMSE as appropriate.

## Industrial example

Six cases: pump failure, warranty cost, supplier delay, resale value, purchase propensity, scrap risk.

## Try it

`python -m labs.structured`

## Architecture

![Reference architecture](../../images/02-structured-ml.svg)

## Before production

Define the decision owner, input contract, independent evaluation set, baseline, latency budget, business KPI and rollback plan. Document failure modes and what happens when data or inference is unavailable.

[Return to handbook](../../README.md)
