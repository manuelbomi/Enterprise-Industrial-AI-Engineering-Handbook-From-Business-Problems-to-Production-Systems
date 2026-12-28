"""Bitemporal revisions, delayed labels and explicit online/offline feature parity."""
from __future__ import annotations

import json
from dataclasses import dataclass, replace

from projects.data_engineering.fixtures import START


@dataclass(frozen=True)
class Revision:
    tenant: str
    asset: str
    event_id: str
    event_time: int
    known_at: int
    version: int
    value: float | None  # None = tombstone, not a measurement of zero.


def as_of(rows: list[Revision], tenant: str, asset: str, decision_time: int, window_seconds=600):
    """Choose latest KNOWN revision before filtering effective event time.

    This order is essential: filtering effective time first could resurrect a
    corrected/deleted record whose latest version no longer belongs in the window.
    """
    latest = {}
    for row in rows:
        if row.tenant != tenant or row.asset != asset or row.known_at > decision_time:
            continue
        prior = latest.get(row.event_id)
        if prior is None or row.version > prior.version:
            latest[row.event_id] = row
        elif row.version == prior.version and row != prior:
            raise ValueError("conflicting revision")
    return sorted((r for r in latest.values()
                   if r.value is not None and decision_time-window_seconds < r.event_time <= decision_time),
                  key=lambda r: (r.event_time, r.event_id))


def mean_feature(rows, tenant, asset, at):
    observations = as_of(rows, tenant, asset, at)
    return sum(r.value for r in observations) / len(observations) if observations else None


def fixtures():
    return [
        Revision("A", "pump", "a", START+100, START+105, 1, 10),
        Revision("A", "pump", "a", START+100, START+400, 2, 80),  # later correction
        Revision("A", "pump", "b", START+120, START+300, 1, 30),  # delayed
        Revision("A", "pump", "c", START+130, START+135, 1, 20),
        Revision("A", "pump", "c", START+130, START+450, 2, None),  # tombstone
        Revision("B", "pump", "a", START+100, START+105, 1, 999),  # isolated
        Revision("A", "pump", "future", START+800, START+805, 1, 1000),
    ]


def labels_at(decisions, failures, horizon, training_cutoff):
    """A label needs the entire future window observed by training cutoff.

    failures is assumed to be a complete, independently closed outcome feed, with
    failure event time and confirmation time. Late confirmations render a row
    unknown rather than a negative. Real systems require feed-completeness watermarks.
    """
    if horizon <= 0:
        raise ValueError("positive label horizon required")
    result = []
    for tenant, asset, decision in decisions:
        matching = [(event, known) for t, a, event, known in failures
                    if t == tenant and a == asset and decision < event <= decision+horizon]
        if decision+horizon > training_cutoff or any(known > training_cutoff for _, known in matching):
            result.append(None)
        else:
            result.append(int(bool(matching)))
    return result


def purge_split(decisions, horizon, boundary):
    """Intervals intersecting the temporal boundary leave the training set."""
    return ([d for d in decisions if d+horizon <= boundary],
            [d for d in decisions if d >= boundary],
            [d for d in decisions if d < boundary < d+horizon])


def run():
    rows = fixtures()
    times = [START+200, START+350, START+420, START+500]
    means = [mean_feature(rows, "A", "pump", at) for at in times]
    # Simulate online source containing only known arrivals at each decision.
    online = [mean_feature([r for r in rows if r.known_at <= at], "A", "pump", at) for at in times]
    assert means == online == [15, 20, 130/3, 55]
    # Bad historical training: using correction that was actually known later.
    falsely_known = [replace(row, known_at=START) for row in rows]
    leaky = [mean_feature(falsely_known, "A", "pump", at) for at in times]
    decisions = [("A","pump",START+x) for x in (0,200,400,600)]
    labels = labels_at(decisions, [("A","pump",START+250,START+450)], 180, START+420)
    tr, te, purge = purge_split([START+i for i in range(0,1000,100)], 180, START+600)
    return {"decision_offsets_seconds": [t-START for t in times], "correct_feature": means,
            "leaky_latest_feature": leaky, "parity_matches": len(times),
            "labels_with_incomplete_outcomes": labels,
            "purged_train_test": [len(tr),len(te),len(purge)]}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
