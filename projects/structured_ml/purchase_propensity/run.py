"""Predict a purchase in 30 days; do not confuse propensity with causal uplift."""
import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from projects.structured_ml.common import binary_experiment, print_report

FEATURES = ["fleet_size", "quote_count", "months_since_purchase", "service_spend_usd",
            "days_since_contact"]


def generate(n=6500, seed=42):
    rng = np.random.default_rng(seed)
    frame = pd.DataFrame({
        "decision_day": rng.integers(0, 720, n),
        "fleet_size": rng.integers(1, 150, n),
        "quote_count": rng.poisson(2, n),
        "months_since_purchase": rng.uniform(1, 72, n),
        "service_spend_usd": rng.uniform(0, 50000, n),
        "days_since_contact": rng.integers(1, 180, n),
    })
    # Only prior, approved business signals are used; never sensitive traits,
    # post-decision quotes or the future purchase itself.
    z = (-4 + .012 * frame.fleet_size + .5 * frame.quote_count
         + .02 * frame.months_since_purchase + .000025 * frame.service_spend_usd
         - .008 * frame.days_since_contact)
    frame["purchase_in_30_days"] = rng.binomial(1, expit(z))
    return frame


def run():
    # A different regularization strength illustrates a model selection choice;
    # the generic logistic baseline can legitimately perform just as well.
    model = make_pipeline(StandardScaler(), LogisticRegression(C=.2, max_iter=1000))
    return binary_experiment(generate(), "decision_day", FEATURES, "purchase_in_30_days",
                             model, gap=30, action_cost=50, loss=3000, effectiveness=.1,
                             name="purchase_propensity")


if __name__ == "__main__":
    print_report(run())
