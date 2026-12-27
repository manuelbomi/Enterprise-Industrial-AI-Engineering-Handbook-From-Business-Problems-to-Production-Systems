"""Compare six business models against simple baselines on independent synthetic rows.

Run: python -m labs.structured_study --case pump_failure
Run all: python -m labs.structured_study
The original generators are reused to preserve the first edition's examples.
No results from these artificial observations establish field performance.
"""
import argparse
import json
import time
import numpy as np
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (average_precision_score, roc_auc_score, brier_score_loss,
                             precision_score, recall_score, mean_absolute_error,
                             mean_squared_error, confusion_matrix)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from labs.structured import cases


def split_rows(X, y, classification):
    """Three disjoint partitions: fit, choose policy, final evaluation.

    Random splitting is valid only for this generator's independent rows.
    Real fleets need time/asset-aware splitting and a prediction-horizon purge.
    """
    y = np.asarray(y)
    train, remaining = train_test_split(
        np.arange(len(y)), test_size=.4, random_state=42,
        stratify=y if classification else None)
    validation, test = train_test_split(
        remaining, test_size=.5, random_state=42,
        stratify=y[remaining] if classification else None)
    return train, validation, test


def choose_threshold(y, probability, false_positive_cost, false_negative_cost):
    """Choose the cheapest illustrative error policy on validation only.

    Costs assume no charge for true positives and complete prevention.
    A real intervention model must include inspection costs and effectiveness.
    """
    y, probability = np.asarray(y), np.asarray(probability)
    if (y.shape != probability.shape or y.ndim != 1 or not len(y)
            or not np.isin(y, [0, 1]).all()
            or not np.isfinite(probability).all()
            or np.any((probability < 0) | (probability > 1))
            or not np.isfinite([false_positive_cost, false_negative_cost]).all()
            or min(false_positive_cost, false_negative_cost) < 0):
        raise ValueError("Expected binary labels, finite probabilities and nonnegative costs")
    # Include policies that flag everyone and no one, not only 0.5.
    candidates = np.r_[0., np.unique(probability), np.nextafter(1., 2.)]
    def cost(t):
        alert = probability >= t
        return (false_positive_cost * np.sum(alert & (y == 0))
                + false_negative_cost * np.sum(~alert & (y == 1)))
    return float(min(candidates, key=cost))


def study(name, X, y, model, classification, kwargs):
    """Fit the named algorithm and two transparent comparators on identical rows."""
    y = np.asarray(y)
    train, val, test = split_rows(X, y, classification)
    numeric = X.select_dtypes(include="number").columns.tolist()
    categorical = [c for c in X.columns if c not in numeric]
    # Fit scaling and category vocabulary inside the pipeline, never on test data.
    prep = ColumnTransformer([
        ("numbers", StandardScaler(), numeric),
        ("categories", OneHotEncoder(handle_unknown="ignore"), categorical)])
    linear = make_pipeline(prep, LogisticRegression(max_iter=1000)
                           if classification else Ridge())
    dummy = DummyClassifier(strategy="prior") if classification else DummyRegressor(strategy="median")
    results = []
    for label, estimator, fit_kwargs in [
        ("naive", dummy, {}), ("linear", linear, {}), ("primary", clone(model), kwargs)]:
        start = time.perf_counter()
        estimator.fit(X.iloc[train], y[train], **fit_kwargs)
        elapsed = time.perf_counter() - start
        row = {"model": label, "fit_seconds": elapsed}
        if classification:
            # A score is not necessarily a calibrated probability; report Brier too.
            pv = estimator.predict_proba(X.iloc[val])[:, 1]
            pt = estimator.predict_proba(X.iloc[test])[:, 1]
            threshold = choose_threshold(y[val], pv, 50, 500)
            decision = pt >= threshold
            tn, fp, fn, tp = confusion_matrix(y[test], decision, labels=[0, 1]).ravel()
            row.update(AP=float(average_precision_score(y[test], pt)),
                       ROC_AUC=float(roc_auc_score(y[test], pt)),
                       Brier=float(brier_score_loss(y[test], pt)),
                       precision=float(precision_score(y[test], decision, zero_division=0)),
                       recall=float(recall_score(y[test], decision, zero_division=0)),
                       threshold=threshold, confusion=[int(tn), int(fp), int(fn), int(tp)],
                       scenario_error_cost=int(50*fp+500*fn))
        else:
            prediction = estimator.predict(X.iloc[test])
            row.update(MAE=float(mean_absolute_error(y[test], prediction)),
                       RMSE=float(np.sqrt(mean_squared_error(y[test], prediction))))
        results.append(row)
    return {"case": name, "synthetic": True, "seed": 42,
            "split_sizes": [len(train), len(val), len(test)],
            "test_prevalence": float(y[test].mean()) if classification else None,
            "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", default="all", choices=["all", "pump_failure",
        "warranty_cost", "supplier_delay", "resale_value", "purchase_propensity", "scrap_risk"])
    parser.add_argument("--rows", type=int, default=4000)
    args = parser.parse_args()
    if args.rows < 1000:
        parser.error("Use at least 1000 synthetic rows")
    for case in cases(args.rows):
        if args.case in ("all", case[0]):
            print(json.dumps(study(*case), indent=2))


if __name__ == "__main__":
    main()
