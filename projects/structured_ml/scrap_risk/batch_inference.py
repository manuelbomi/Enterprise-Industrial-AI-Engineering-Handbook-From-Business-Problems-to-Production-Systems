"""A local artifact hand-off and strict feature-validation demonstration.

Run: python -m projects.structured_ml.scrap_risk.batch_inference
This uses a temporary directory and an XGBoost native JSON model. Only load
trusted, versioned model artifacts. No API is exposed; no pickle is used.
"""
import hashlib
import json
from pathlib import Path
import tempfile
import numpy as np
from xgboost import XGBClassifier
from projects.structured_ml.common import chronological_split, checked_features
from projects.structured_ml.scrap_risk.run import generate, FEATURES

CONTRACT_VERSION = "scrap-risk-v1"
# Broad synthetic domain checks, not approved manufacturing/safety limits.
RANGES = {
    "heat_input_kj_mm": (0., 10.),
    "thickness_mm": (0., 50.),
    "humidity_pct": (0., 100.),
    "tool_hours": (0., 100000.),
    "gas_flow_lpm": (0., 100.),
}


def validate_batch(frame):
    data = checked_features(frame, FEATURES)
    if data.columns.tolist() != FEATURES or not len(data):
        raise ValueError("Empty or invalid feature batch")
    for feature, (low, high) in RANGES.items():
        if not data[feature].between(low, high).all():
            raise ValueError(f"Out-of-domain {feature}; manual review")
    return data


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run():
    data = generate()
    train, _, _, test = chronological_split(data, "production_day", gap=7)
    model = XGBClassifier(n_estimators=140, max_depth=3, learning_rate=.05,
                          random_state=42, n_jobs=2)
    model.fit(validate_batch(train), train.scrap)
    # Demonstrate exact round trip of raw scores, not deployment of the
    # calibrated decision policy from the benchmark.
    sample = validate_batch(test.iloc[:10])
    expected = model.predict_proba(sample)[:, 1]
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "model.json"
        model.save_model(path)
        manifest = {"contract_version": CONTRACT_VERSION, "features": FEATURES,
                    "sha256": sha256(path)}
        # In production, obtain this manifest from an authenticated registry.
        if manifest["sha256"] != sha256(path) or manifest["features"] != FEATURES:
            raise ValueError("Artifact or schema mismatch")
        loaded = XGBClassifier()
        loaded.load_model(path)
        actual = loaded.predict_proba(sample)[:, 1]
        np.testing.assert_allclose(actual, expected, rtol=1e-6, atol=1e-7)
        return {"synthetic": True, "contract": CONTRACT_VERSION,
                "rows": len(sample), "max_roundtrip_error": float(np.max(abs(actual-expected))),
                "artifact_bytes": path.stat().st_size}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
