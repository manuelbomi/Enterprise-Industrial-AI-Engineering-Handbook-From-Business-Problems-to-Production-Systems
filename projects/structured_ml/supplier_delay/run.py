"""At PO release, estimate the chance an order arrives after its promised date."""
import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score
from projects.structured_ml.common import binary_experiment, print_report, chronological_split, checked_features

FEATURES = ["prior_late_rate", "capacity_utilization", "open_orders", "lead_days", "lot_size"]


def generate(n=6500, seed=42):
    """One row per PO. Prior vendor signals are simulated release-time snapshots.

    They are not aggregates made from future deliveries. In a real warehouse,
    compute late rate from only closed orders with receipt_time <= release_time.
    """
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({
        "release_day": rng.integers(0, 720, n),
        "supplier_id": rng.integers(0, 50, n),  # audit/grouping, not a feature
        "prior_late_rate": rng.beta(2, 8, n),
        "capacity_utilization": rng.uniform(.45, 1, n),
        "open_orders": rng.poisson(14, n),
        "lead_days": rng.integers(3, 31, n),
        "lot_size": rng.integers(20, 1000, n),
    })
    # Nonlinearity: congestion matters especially near high utilization.
    logit = (-3.4 + 4 * df.prior_late_rate + 2.5 * (df.capacity_utilization > .86)
             * (df.open_orders > 14) + .025 * df.open_orders - .035 * df.lead_days
             + .001 * df.lot_size + .0008 * df.release_day)
    df["late"] = rng.binomial(1, expit(logit))
    return df


def run():
    df = generate()
    # Tune only inside the outer TRAIN fold; reserve calibration, policy
    # selection and test for their intended independent purposes.
    outer_train, _, _, _ = chronological_split(df, "release_day", gap=45)
    cut = outer_train.release_day.quantile(.75)
    inner_train = outer_train[outer_train.release_day < cut-45]
    inner_val = outer_train[outer_train.release_day >= cut]
    scores = []
    for leaf_size in (8, 18, 36):
        # Deep trees memorize orders; minimum leaf size limits overfitting.
        model = RandomForestClassifier(n_estimators=120, min_samples_leaf=leaf_size,
                                       random_state=42, n_jobs=2)
        model.fit(checked_features(inner_train, FEATURES), inner_train.late)
        p = model.predict_proba(checked_features(inner_val, FEATURES))[:, 1]
        scores.append({"min_samples_leaf": leaf_size,
                       "inner_validation_AP": float(average_precision_score(inner_val.late, p))})
    winner = max(scores, key=lambda row: row["inner_validation_AP"])
    forest = RandomForestClassifier(n_estimators=120, min_samples_leaf=winner["min_samples_leaf"],
                                    random_state=42, n_jobs=2)
    report = binary_experiment(df, "release_day", FEATURES, "late", forest,
                               gap=45, action_cost=3000, loss=25000, effectiveness=.6,
                               name="supplier_delay")
    report["training_only_tuning"] = scores
    report["selected_min_samples_leaf"] = winner["min_samples_leaf"]
    return report


if __name__ == "__main__":
    print_report(run())
