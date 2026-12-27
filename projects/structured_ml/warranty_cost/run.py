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

def main():
    df = generate().sample(frac=1, random_state=42)
    train, test = df.iloc[:4800], df.iloc[4800:]
    # Independent synthetic rows permit random splitting; real claims need
    # chronological settlement-aware splits and vehicle grouping.
    median = train.groupby("component").cost.median()
    baseline = test.component.map(median).fillna(train.cost.median())
    print("baseline MAE", mean_absolute_error(test.cost, baseline))
    predictions = {}
    for q in (.1, .5, .9):
        model = CatBoostRegressor(loss_function=f"Quantile:alpha={q}",
                                  iterations=150, depth=5, verbose=False,
                                  thread_count=2, random_seed=42,
                                  allow_writing_files=False)
        model.fit(train[FEATURES], train.cost, cat_features=CATEGORIES)
        pred = model.predict(test[FEATURES])
        predictions[q] = pred
        print(q, "pinball loss", mean_pinball_loss(test.cost, pred, alpha=q))
    lo, mid, hi = [predictions[q] for q in (.1, .5, .9)]
    print("median MAE", mean_absolute_error(test.cost, mid))
    print("raw interval coverage", np.mean((test.cost >= lo) & (test.cost <= hi)))
    print("quantile crossing fraction", np.mean((lo > mid) | (mid > hi)))

if __name__ == "__main__":
    main()
