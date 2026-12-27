"""Shared, readable experiment utilities for the independent Volume 2 projects.

All models run locally. The synthetic labels are not evidence of field ROI.
The four chronological folds are deliberately separate: fit, calibrate,
select the decision policy, and finally evaluate on untouched test data.
"""
from __future__ import annotations

import json
import time
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    average_precision_score, brier_score_loss, confusion_matrix,
    mean_absolute_error, mean_squared_error, roc_auc_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def chronological_split(frame: pd.DataFrame, time_column: str, gap: int = 0):
    """Split by whole days; leave a gap for delayed outcomes at each boundary.

    A gap of 30 means training outcomes with a 30-day horizon are known
    before calibration starts. Day values are integer days, not row indices.
    A real pipeline must also verify actual label publication timestamps.
    """
    days = frame[time_column].to_numpy()
    if not len(days) or not np.isfinite(days).all() or gap < 0:
        raise ValueError("Require finite timestamps and nonnegative gap")
    unique = np.unique(days)
    cuts = [unique[int(len(unique) * p)] for p in (.50, .65, .80)]
    a, b, c = cuts
    masks = [days < a - gap, (days >= a) & (days < b - gap),
             (days >= b) & (days < c - gap), days >= c]
    splits = tuple(frame.loc[m].copy() for m in masks)
    if any(len(s) == 0 for s in splits):
        raise ValueError("Not enough elapsed time for four folds and label gap")
    return splits


def checked_features(frame, features):
    """Strict numeric serving contract. Missing columns or NaNs fail closed.

    Ignore other columns (including outcomes) rather than accidentally
    training on them. In production also validate units/ranges/contract version.
    """
    if len(set(features)) != len(features) or not features:
        raise ValueError("Feature allowlist must be nonempty and unique")
    x = frame.loc[:, features]
    if not all(pd.api.types.is_numeric_dtype(x[c]) for c in features):
        raise ValueError("Expected numeric features")
    if not np.isfinite(x.to_numpy(dtype=float)).all():
        raise ValueError("Nonfinite input: route to manual fallback")
    return x


def calibrate(model, x_cal, y_cal):
    """Fit sigmoid calibration on a separate fold, never the final test.

    Raw scores can be extreme; clipping permits stable log-odds. The
    fitted intercept/slope learn whether scores systematically overstate risk.
    """
    def log_odds(x):
        p = np.clip(model.predict_proba(x)[:, 1], 1e-6, 1 - 1e-6)
        return np.log(p / (1 - p)).reshape(-1, 1)

    if len(np.unique(y_cal)) != 2:
        raise ValueError("Calibration requires both classes")
    calibrator = LogisticRegression(C=1000).fit(log_odds(x_cal), y_cal)
    return lambda x: calibrator.predict_proba(log_odds(x))[:, 1]


def decision_value(labels, scores, threshold, action_cost, loss, effectiveness):
    """Scenario value assuming a single intervention opportunity per row.

    A predicted event is not necessarily preventable. Effectiveness must be
    estimated by a controlled pilot. For repeated asset-day alerts, first
    deduplicate into work orders; do not use this row proxy as fleet savings.
    """
    y, p = np.asarray(labels), np.asarray(scores)
    if (y.ndim != 1 or y.shape != p.shape or not np.isin(y, [0, 1]).all()
            or not np.isfinite(p).all() or np.any((p < 0) | (p > 1))
            or not np.isfinite([threshold, action_cost, loss, effectiveness]).all()
            or min(action_cost, loss, effectiveness) < 0 or effectiveness > 1):
        raise ValueError("Invalid labels, probabilities or cost assumptions")
    alert = p >= threshold
    return float(np.sum(alert * (y * loss * effectiveness - action_cost)))


def select_policy(labels, scores, action_cost, loss, effectiveness):
    """Maximize validation value, including the option to never intervene.

    Ties prefer fewer actions. A fixed policy chosen on validation is then
    measured once on test, even if the result is worse than a simple rule.
    """
    candidates = np.r_[0., np.linspace(.01, 1, 100), np.nextafter(1., 2.)]
    return float(max(candidates, key=lambda t: (
        decision_value(labels, scores, t, action_cost, loss, effectiveness), t)))


def calibration_bins(y, p):
    """Reliability table: compare observed rate and average predicted risk."""
    result = []
    for i in range(5):
        lo, hi = i / 5, (i + 1) / 5
        mask = (p >= lo) & ((p < hi) if i < 4 else (p <= hi))
        if mask.any():
            result.append({"count": int(mask.sum()), "mean_probability": float(p[mask].mean()),
                           "event_rate": float(y[mask].mean())})
    return result


def binary_experiment(frame, time_column, features, target, primary, *,
                      gap, action_cost, loss, effectiveness, name):
    """Compare a prior, linear model and primary model on identical folds."""
    train, calibration, policy, test = chronological_split(frame, time_column, gap)
    x_train, x_cal, x_val, x_test = [checked_features(f, features)
                                    for f in (train, calibration, policy, test)]
    y_train, y_cal, y_val, y_test = [f[target].to_numpy()
                                    for f in (train, calibration, policy, test)]
    if not all(np.isin(y, [0, 1]).all() and len(np.unique(y)) == 2
               for y in (y_train, y_cal, y_val, y_test)):
        raise ValueError("Each fold must contain both classes")
    models = [("training_prior", DummyClassifier(strategy="prior")),
              ("logistic_baseline", make_pipeline(StandardScaler(),
                                                  LogisticRegression(max_iter=1000))),
              ("primary", primary)]
    rows = []
    for label, model in models:
        start = time.perf_counter()
        model.fit(x_train, y_train)
        seconds = time.perf_counter() - start
        # Compare raw and calibrated probabilities rather than claiming that
        # calibration must improve all models. The dummy prior stays fixed.
        raw = model.predict_proba(x_test)[:, 1]
        predict = (lambda x: model.predict_proba(x)[:, 1]) if label == "training_prior" else calibrate(model, x_cal, y_cal)
        threshold = select_policy(y_val, predict(x_val), action_cost, loss, effectiveness)
        scores = predict(x_test)
        decision = scores >= threshold
        tn, fp, fn, tp = confusion_matrix(y_test, decision, labels=[0, 1]).ravel()
        rows.append({
            "model": label, "fit_seconds": seconds,
            "ap": float(average_precision_score(y_test, scores)),
            "roc_auc": float(roc_auc_score(y_test, scores)),
            "raw_brier": float(brier_score_loss(y_test, raw)),
            "calibrated_brier": float(brier_score_loss(y_test, scores)),
            "threshold": threshold, "alerts": int(decision.sum()),
            "precision": float(tp / max(1, tp + fp)), "recall": float(tp / max(1, tp + fn)),
            "confusion_tn_fp_fn_tp": [int(n) for n in (tn, fp, fn, tp)],
            "scenario_value": decision_value(y_test, scores, threshold, action_cost, loss, effectiveness),
            "reliability_bins": calibration_bins(y_test, scores),
        })
    return {"case": name, "synthetic": True, "fold_sizes": [len(f) for f in (train, calibration, policy, test)],
            "gap_days": gap, "test_prevalence": float(y_test.mean()), "models": rows,
            "assumptions": {"action_cost_usd": action_cost, "loss_or_margin_usd": loss,
                            "effectiveness_assumption": effectiveness}}


def regression_experiment(frame, time_column, features, target, primary, *, name, gap=0):
    """Chronological appraisal comparison; report group-specific error too."""
    train, _, _, test = chronological_split(frame, time_column, gap)
    x_train, x_test = checked_features(train, features), checked_features(test, features)
    y_train, y_test = train[target].to_numpy(), test[target].to_numpy()
    rows = []
    for label, model in [
        ("median", DummyRegressor(strategy="median")),
        ("ridge", make_pipeline(StandardScaler(), Ridge(alpha=1.0))),
        ("primary", primary),
    ]:
        start = time.perf_counter()
        model.fit(x_train, y_train)
        seconds = time.perf_counter() - start
        # All models use the same nonnegative price policy.
        p = np.maximum(0, model.predict(x_test))
        rows.append({"model": label, "fit_seconds": seconds,
                     "mae_usd": float(mean_absolute_error(y_test, p)),
                     "rmse_usd": float(np.sqrt(mean_squared_error(y_test, p))),
                     "mean_signed_error_usd": float(np.mean(p-y_test)),
                     "older_equipment_mae_usd": float(mean_absolute_error(y_test[test.age_years >= 8],
                                                                       p[test.age_years >= 8]))})
    return {"case": name, "synthetic": True, "train_rows": len(train), "test_rows": len(test), "models": rows}


def print_report(report):
    print(json.dumps(report, indent=2, allow_nan=False))
