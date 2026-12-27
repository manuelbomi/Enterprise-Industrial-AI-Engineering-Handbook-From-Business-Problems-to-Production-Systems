"""Synthetic longitudinal pump risk experiment. Run from repository root."""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score, precision_score, recall_score
from sklearn.dummy import DummyClassifier
from projects.structured_ml.common import decision_value, select_policy
from xgboost import XGBClassifier

def generate(seed=42, assets=120, days=180):
    """Simulate daily observations and failure events, not real equipment."""
    rng = np.random.default_rng(seed)
    rows = []
    for asset in range(assets):
        wear = rng.uniform(0, 1)
        for day in range(days):
            # A latent wear state drives both sensor changes and event risk.
            wear = max(0, wear + rng.normal(.012, .03))
            temp = 65 + 12 * wear + rng.normal(0, 3)
            vibration = .5 + wear + rng.normal(0, .2)
            pressure = 210 - 8 * wear + rng.normal(0, 4)
            event = rng.random() < min(.25, .001 + .008 * wear**2)
            rows.append((asset, day, temp, vibration, pressure, int(event)))
            if event:
                wear = rng.uniform(0, .2)  # simulated repair
    df = pd.DataFrame(rows, columns=["asset", "day", "temperature", "vibration", "pressure", "event"])
    # Predict events strictly AFTER the observation, with seven days of follow-up.
    future = [df.groupby("asset").event.shift(-k) for k in range(1, 8)]
    df["target"] = pd.concat(future, axis=1).max(axis=1, skipna=False)
    # Score assets operating at the observation cutoff, not the failed
    # asset on the day of a recorded failure. Keep failed days when
    # constructing future labels above; excluding them earlier would
    # erase the event we are trying to predict.
    return df.dropna(subset=["target"]).loc[lambda d: d.event == 0].reset_index(drop=True)

def partitions(df):
    """Separate time AND assets; purge label windows at each boundary."""
    return (df[(df.asset < 80) & (df.day < 93)],
            df[(df.asset >= 80) & (df.asset < 100) & (df.day >= 100) & (df.day < 133)],
            df[(df.asset >= 100) & (df.day >= 140)])

def run():
    train, val, test = partitions(generate())
    # Feature allowlist excludes both event and target, plus asset identity.
    features = ["temperature", "vibration", "pressure"]
    results = []
    for name, model in [
        ("prior", DummyClassifier(strategy="prior")),
        ("logistic", make_pipeline(StandardScaler(), LogisticRegression())),
        ("xgboost", XGBClassifier(n_estimators=100, max_depth=3, learning_rate=.05,
                                  n_jobs=2, random_state=42)),
    ]:
        model.fit(train[features], train.target)
        # Threshold is chosen on validation only. These are per-observation
        # scenario economics; overlapping seven-day windows count events
        # more than once, so never interpret this as fleet savings.
        pv = model.predict_proba(val[features])[:, 1]
        threshold = select_policy(val.target, pv, 250, 8000, .6)
        pt = model.predict_proba(test[features])[:, 1]
        alerts = pt >= threshold
        results.append({"model": name, "AP": float(average_precision_score(test.target, pt)),
                        "ROC_AUC": float(roc_auc_score(test.target, pt)),
                        "Brier": float(brier_score_loss(test.target, pt)),
                        "precision": float(precision_score(test.target, alerts, zero_division=0)),
                        "recall": float(recall_score(test.target, alerts, zero_division=0)),
                        "threshold": float(threshold), "alert_fraction": float(alerts.mean()),
                        "scenario_row_value": decision_value(test.target, pt, threshold, 250, 8000, .6)})
        if name == "xgboost":
            # TreeSHAP contributions are in raw log-odds, not probabilities.
            # Check that feature contributions + bias reconstruct the margin.
            # Feature explanations do not establish causes of physical faults.
            import xgboost as xgb
            matrix = xgb.DMatrix(test[features].iloc[:5])
            contributions = model.get_booster().predict(matrix, pred_contribs=True)
            margins = model.get_booster().predict(matrix, output_margin=True)
            np.testing.assert_allclose(contributions.sum(axis=1), margins, atol=1e-5)
            results[-1]["first_row_log_odds_contributions"] = dict(
                zip(features + ["bias"], map(float, contributions[0])))
    return {"synthetic": True, "fold_sizes": list(map(len, (train, val, test))),
            "test_prevalence": float(test.target.mean()), "models": results}


if __name__ == "__main__":
    import json
    print(json.dumps(run(), indent=2, allow_nan=False))
