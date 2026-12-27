import numpy as np
import pandas as pd
import pytest
from projects.structured_ml.common import (
    checked_features, chronological_split, decision_value, select_policy,
)
from projects.structured_ml.warranty_cost.run import conformal_radius
from projects.structured_ml.supplier_delay.run import generate as supplier_data, FEATURES as supplier_features
from projects.structured_ml.resale_value.run import generate as resale_data, FEATURES as resale_features
from projects.structured_ml.purchase_propensity.run import generate as sales_data, FEATURES as sales_features
from projects.structured_ml.scrap_risk.run import generate as scrap_data, FEATURES as scrap_features


@pytest.mark.parametrize("generator,features,time,target,gap", [
    (supplier_data, supplier_features, "release_day", "late", 45),
    (resale_data, resale_features, "appraisal_day", "sale_price_usd", 45),
    (sales_data, sales_features, "decision_day", "purchase_in_30_days", 30),
    (scrap_data, scrap_features, "production_day", "scrap", 7),
])
def test_data_contract_and_temporal_purge(generator, features, time, target, gap):
    df = generator()
    assert df.equals(generator())
    assert target not in features and time not in features
    assert checked_features(df, features).shape == (len(df), len(features))
    folds = chronological_split(df, time, gap)
    for a, b in zip(folds, folds[1:]):
        assert a[time].max() + gap < b[time].min()
        assert set(a.index).isdisjoint(b.index)


def test_policy_and_no_action_fallback():
    assert decision_value([1, 0], [.8, .2], .5, 10, 100, .5) == 40
    assert select_policy([0, 0], [.2, 1.], 10, 100, .5) > 1
    with pytest.raises(ValueError):
        decision_value([1], [np.nan], .5, 10, 100, .5)


def test_strict_features():
    with pytest.raises(ValueError):
        checked_features(pd.DataFrame({"a": [np.inf]}), ["a"])
    with pytest.raises(KeyError):
        checked_features(pd.DataFrame({"a": [1]}), ["b"])


def test_conformal_expansion():
    assert conformal_radius([1, 2, 3, 4], [0, 0, 0, 0], [1, 1, 1, 1], .8) == 3
    with pytest.raises(ValueError):
        conformal_radius([1], [0], [2], .99)


def test_batch_contract_rejects_impossible_sensor_value():
    from projects.structured_ml.scrap_risk.batch_inference import validate_batch
    frame = scrap_data().iloc[:3].copy()
    assert len(validate_batch(frame)) == 3
    frame.loc[frame.index[0], "humidity_pct"] = 101.
    with pytest.raises(ValueError, match="humidity_pct"):
        validate_batch(frame)
