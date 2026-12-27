from projects.structured_ml.pump_failure.run import generate, partitions

def test_future_labels_and_partitions():
    df = generate()
    assert df.target.isin([0, 1]).all()
    assert df.day.max() == 172
    assert not df.event.any()
    train, val, test = partitions(df)
    assert set(train.asset).isdisjoint(val.asset)
    assert set(train.asset).isdisjoint(test.asset)
    assert set(val.asset).isdisjoint(test.asset)
    assert train.day.max() + 7 < val.day.min()
    assert val.day.max() + 7 < test.day.min()
    assert all(x.target.nunique() == 2 for x in (train, val, test))
