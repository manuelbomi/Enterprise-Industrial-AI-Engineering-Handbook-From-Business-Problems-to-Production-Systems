"""Synthetic warranty intake cost and uncertainty experiment."""
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from sklearn.metrics import mean_absolute_error, mean_pinball_loss

CATEGORIES = ["component", "region", "vehicle"]
FEATURES = CATEGORIES + ["age", "estimated_hours", "labor_rate"]

def generate(n=6000, seed=42):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({
        "component": rng.choice(["pump", "engine", "electrical"], n),
        "region": rng.choice(["east", "west"], n),
        "vehicle": rng.choice(["lift", "truck"], n),
        "age": rng.uniform(1, 10, n),
        "estimated_hours": rng.uniform(2, 30, n),
        "labor_rate": rng.uniform(80, 180, n)})
    # Actual cost is known after settlement, never at intake.
    parts = df.component.map({"pump": 2200, "engine": 6500, "electrical": 900})
    df["cost"] = np.maximum(0, parts + df.estimated_hours * df.labor_rate
                            + 150 * df.age + rng.normal(0, 500, n))
    return df

def run():
    df = generate().sample(frac=1, random_state=42)
    train, calibration, test = df.iloc[:4200], df.iloc[4200:5100], df.iloc[5100:]
    # Independent synthetic rows permit random splitting; real claims need
    # chronological settlement-aware splits and vehicle grouping.
    median = train.groupby("component").cost.median()
    baseline = test.component.map(median).fillna(train.cost.median())
    report = {"synthetic": True, "fold_sizes": [len(train), len(calibration), len(test)],
              "baseline_mae_usd": float(mean_absolute_error(test.cost, baseline))}
    # A conditional-mean model is better aligned with expected aggregate
    # exposure than a median model, although accounting needs other inputs.
    mean_model = CatBoostRegressor(loss_function="RMSE", iterations=150, depth=5,
                                   verbose=False, thread_count=2, random_seed=42,
                                   allow_writing_files=False)
    mean_model.fit(train[FEATURES], train.cost, cat_features=CATEGORIES)
    mean_prediction = mean_model.predict(test[FEATURES])
    report["mean_model_mae_usd"] = float(mean_absolute_error(test.cost, mean_prediction))
    report["mean_model_signed_error_usd"] = float(np.mean(mean_prediction - test.cost))
    calibration_predictions = {}
    predictions = {}
    for q in (.1, .5, .9):
        model = CatBoostRegressor(loss_function=f"Quantile:alpha={q}",
                                  iterations=150, depth=5, verbose=False,
                                  thread_count=2, random_seed=42,
                                  allow_writing_files=False)
        model.fit(train[FEATURES], train.cost, cat_features=CATEGORIES)
        pred = model.predict(test[FEATURES])
        predictions[q] = pred
        calibration_predictions[q] = model.predict(calibration[FEATURES])
        report[f"pinball_q{q}"] = float(mean_pinball_loss(test.cost, pred, alpha=q))
    lo, mid, hi = [predictions[q] for q in (.1, .5, .9)]
    report["median_mae_usd"] = float(mean_absolute_error(test.cost, mid))
    report["raw_interval_coverage"] = float(np.mean((test.cost >= lo) & (test.cost <= hi)))
    report["quantile_crossing_fraction"] = float(np.mean((lo > mid) | (mid > hi)))
    # Sort predicted quantiles at each row to repair crossing. Apply this
    # same policy to calibration and test. Then split-conformal calibration
    # expands the interval using only calibration residuals.
    cal_lo, _, cal_hi = np.sort(np.stack(list(calibration_predictions.values())), axis=0)
    lo, _, hi = np.sort(np.stack([lo, mid, hi]), axis=0)
    correction = conformal_radius(calibration.cost.to_numpy(), cal_lo, cal_hi)
    lower = np.maximum(0, lo - correction)
    upper = hi + correction
    covered = (test.cost >= lower) & (test.cost <= upper)
    report["conformal_radius_usd"] = correction
    report["calibrated_interval_coverage"] = float(covered.mean())
    report["average_interval_width_usd"] = float(np.mean(upper-lower))
    report["coverage_by_component"] = {k: float(covered.loc[test.component == k].mean())
                                       for k in test.component.unique()}
    return report


def conformal_radius(actual, lower, upper, coverage=.8):
    """Finite-sample split-conformal nonnegative expansion in dollars.

    Exchangeable calibration and test claims are required for the marginal
    coverage guarantee; real temporal inflation or supplier shifts may break it.
    """
    actual, lower, upper = map(np.asarray, (actual, lower, upper))
    if (actual.ndim != 1 or actual.shape != lower.shape or actual.shape != upper.shape
            or not len(actual) or not 0 < coverage < 1
            or not np.isfinite([actual, lower, upper]).all() or np.any(lower > upper)):
        raise ValueError("Invalid interval calibration inputs")
    residual = np.maximum(0, np.maximum(lower-actual, actual-upper))
    rank = int(np.ceil((len(residual)+1)*coverage))
    if rank > len(residual):
        raise ValueError("Too few calibration examples for requested coverage")
    return float(np.sort(residual)[rank-1])


if __name__ == "__main__":
    import json
    print(json.dumps(run(), indent=2, allow_nan=False))
