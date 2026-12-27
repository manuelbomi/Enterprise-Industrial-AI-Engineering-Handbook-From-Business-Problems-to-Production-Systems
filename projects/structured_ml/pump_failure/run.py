"""Synthetic longitudinal pump risk experiment. Run from repository root."""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import average_precision_score, brier_score_loss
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
    return df.dropna(subset=["target"]).reset_index(drop=True)

def partitions(df):
    """Separate time AND assets; purge label windows at each boundary."""
    return (df[(df.asset < 80) & (df.day < 93)],
            df[(df.asset >= 80) & (df.asset < 100) & (df.day >= 100) & (df.day < 133)],
            df[(df.asset >= 100) & (df.day >= 140)])

def main():
    train, val, test = partitions(generate())
    features = ["temperature", "vibration", "pressure"]
    for name, model in [
        ("logistic", make_pipeline(StandardScaler(), LogisticRegression())),
        ("xgboost", XGBClassifier(n_estimators=100, max_depth=3, learning_rate=.05, n_jobs=2, random_state=42))]:
        model.fit(train[features], train.target)
        # Choose a threshold on validation only, assuming $250 inspection,
        # $8000 avoidable loss and 60% intervention effectiveness.
        pv = model.predict_proba(val[features])[:, 1]
        thresholds = np.r_[np.linspace(0, 1, 101), 1.01]
        def value(t):
            alert = pv >= t
            return np.sum(alert * (4800 * val.target.to_numpy() - 250))
        threshold = max(thresholds, key=value)
        pt = model.predict_proba(test[features])[:, 1]
        print(name, {"AP": average_precision_score(test.target, pt),
                     "Brier": brier_score_loss(test.target, pt),
                     "threshold": float(threshold),
                     "alert_fraction": float(np.mean(pt >= threshold))})
    print("test prevalence", test.target.mean())

if __name__ == "__main__":
    main()
