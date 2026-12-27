# Hydraulic pump failure prediction — XGBoost

A maintenance planner wants to inspect equipment before a failure, without overwhelming technicians with false alarms. Predict whether a pump will experience an event in the next seven days. This is a synthetic teaching experiment, not a validated maintenance system.

## Data and labels

Each row represents one asset-day. Temperature, vibration and pressure are noisy observations of simulated latent wear. The event column records simulated failures; it must never be a predictor. The target is the maximum event indicator over days t+1 through t+7. Drop rows without complete follow-up and exclude days with an already recorded failure from scoring, after constructing future labels. Repair resets simulated wear. Real systems need maintenance records, operating state, censoring and sensor quality checks.

## Architecture

![Pump risk workflow](architecture.svg)

## Mathematics and decision

Logistic regression estimates p = 1/(1+exp(-z)), where z is a weighted sum of standardized features. For z=1, p is about 0.731. XGBoost instead adds shallow trees to improve a regularized classification objective. Its score is not automatically calibrated.

Compare average precision (ranking under imbalance), Brier score (mean squared probability error) and prevalence. A constant training-prevalence predictor is included. The XGBoost TreeSHAP contributions on five test rows reconstruct the raw margin to numerical tolerance; log-odds contributions are not probability changes or causal evidence. If inspection costs $250, failure loss is $8000 and intervention prevents 60% of loss, the illustrative break-even calibrated probability is 250/(8000×0.6)=5.21%. At 10% risk expected net value is $230. These are assumptions, not measured savings.

The script selects a threshold on validation observations only. Repeated daily alerts can refer to the same event; the row-level utility is a teaching proxy, not fleet ROI. A production evaluation must deduplicate alerts into work orders, model cooldowns and measure intervention effectiveness.

## Run

From repository root after installing requirements:

    python -m projects.structured_ml.pump_failure.run
    python -m pytest -q tests/test_pump_project.py

Training, validation and test use disjoint asset groups and chronological windows, with a seven-day label purge. This deliberately tests transfer to new assets at later times; it is not the only valid split.

## Deployment and alternatives

Start with engineering limits and logistic regression. Use FFT band energy for high-rate vibration, survival analysis for censored time-to-event, or temporal networks when sequences justify complexity. Batch-score daily from a validated feature table, record model version and timestamps, and route alerts to a human CMMS reviewer. Monitor missing sensors, calibration, alert volume and delayed outcomes. Roll back to the prior model or engineering rules. Independent safety controls remain authoritative.

## Exercise

Compare the two models against prevalence. Explain why random row splitting can leak asset history. Add a cooldown policy and evaluate unique failure events rather than daily rows. Do not tune on test outcomes.

Execution status: locally executed with a prior, logistic regression and XGBoost. The logistic baseline actually had higher AP and lower Brier on this synthetic test. See the [measured report](../../../reports/volume-01-02-validation.md). Separate probability calibration and deduplicated event-level policy simulation remain follow-ups.
