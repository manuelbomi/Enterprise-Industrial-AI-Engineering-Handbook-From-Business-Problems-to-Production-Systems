"""Data-quality SLOs and lineage checks on deterministic telemetry.

Completeness uses a known fixture schedule, not merely count of arrived rows.
All values here are educational data-product thresholds, never equipment limits.
"""
from __future__ import annotations

from collections import Counter
import json
import math

from projects.data_engineering.contracts_lab import normalize
from projects.data_engineering.fixtures import REGISTRY, START, make_deliveries


def percentile(values,p):
    """Nearest-rank empirical percentile; nil when there is no evidence."""
    if not 0<p<=1:
        raise ValueError("percentile must be in (0,1]")
    ordered=sorted(values)
    return ordered[math.ceil(p*len(ordered))-1] if ordered else None


def profile(deliveries,samples,now):
    if type(samples) is not int or samples<=0:
        raise ValueError("expected fixture sample count must be positive")
    available=[d for d in deliveries if d.received_at<=now]
    rows,reasons=normalize(available)
    expected={(tenant,site,asset,START+i*60)
              for tenant,site,assets in REGISTRY.values() for asset in assets
              for i in range(samples) if START+i*60<=now}
    observed={(r["tenant"],r["site"],r["asset"],r["event_time"]) for r in rows}
    duplicate_sample_slots=len(rows)-len(observed)
    missing=expected-observed
    unexpected=observed-expected
    counts=Counter(reasons)
    invalid=sum(v for k,v in counts.items() if k not in ("accepted","duplicate"))
    p95=percentile([r["available_at"]-r["event_time"] for r in rows],.95)
    valid=(len(available)-invalid)/len(available) if available else None
    completeness=len(expected & observed)/len(expected) if expected else None
    per_scope={}
    for tenant,site,assets in REGISTRY.values():
        for asset in assets:
            scope=(tenant,site,asset)
            subset=[r for r in rows if (r["tenant"],r["site"],r["asset"])==scope]
            name="/".join(scope)
            per_scope[name]={"missing":sum(k[:3]==scope for k in missing),
                             "latest_age_seconds":now-max(r["event_time"] for r in subset) if subset else None}
    # Null KPI is unknown, not green. A single stale asset cannot hide behind
    # global average freshness. Actual expected cadence and SLO depend on process.
    gate=(valid is not None and valid>=.995 and completeness is not None and completeness>=.99
          and p95 is not None and p95<=200 and not unexpected and duplicate_sample_slots==0 and
          counts["conflicting-identity"]==0 and counts["scope-violation"]==0
          and all(v["latest_age_seconds"] is not None and v["latest_age_seconds"]<=240
                  for v in per_scope.values()))
    return {"deliveries":len(available),"accepted":len(rows),"expected":len(expected),
            "invalid":invalid,"duplicate":counts["duplicate"],"missing":len(missing),
            "unexpected":len(unexpected),"duplicate_sample_slots":duplicate_sample_slots,"valid_payload_fraction":valid,"completeness":completeness,
            "p95_arrival_latency_seconds":p95,"scope_health":dict(sorted(per_scope.items())),
            "publish_gate":gate}


def run():
    samples=120
    now=START+(samples-1)*60+190  # after fixture's bounded delayed arrivals
    healthy=make_deliveries(samples=samples,inject_faults=False)
    # Remove an entire scoped asset's last ten records, not random rows. Model
    # the outage and contract failures separately from valid slow arrivals.
    incomplete=[d for d in make_deliveries(samples=samples)
                if not (d.payload.get("tenant")=="division-a" and d.payload.get("asset")=="pump-01"
                        and d.payload["event_time"]>=START+(samples-10)*60)]
    clean=profile(healthy,samples,now)
    degraded=profile(incomplete,samples,now)
    assert clean["publish_gate"] and not degraded["publish_gate"]
    return {"clean":clean,"degraded":degraded}


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
