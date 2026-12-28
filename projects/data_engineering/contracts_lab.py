"""Validate a versioned telemetry contract and preserve delivery disposition."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
from typing import Iterable

from projects.data_engineering.fixtures import Delivery, REGISTRY, make_deliveries

CONTRACT_DIR = Path(__file__).with_name("contracts")
KEY = ("tenant", "site", "asset", "event_id")


def schemas() -> dict[int, dict]:
    return {version: json.loads((CONTRACT_DIR / f"telemetry-v{version}.json").read_text())
            for version in (1, 2)}


def payload_digest(payload: dict) -> str:
    # Finite validated values only. Canonical representation makes key order irrelevant.
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                                    allow_nan=False).encode()).hexdigest()


def validate(delivery: Delivery, validators=None) -> tuple[dict | None, str]:
    """Return normalized row or stable reason. Reject unknown versions and scopes."""
    from jsonschema import Draft202012Validator

    if not isinstance(delivery.payload, dict):
        return None, "invalid-shape"
    payload = delivery.payload
    version = payload.get("schema_version")
    if type(version) is not int or version not in (1, 2):
        return None, "unsupported-version"
    if delivery.gateway not in REGISTRY:
        return None, "untrusted-gateway"
    if validators is None:
        validators = {v: Draft202012Validator(s) for v, s in schemas().items()}
    # JSON Schema 'number' alone is not a finite IEEE-float check; enforce it.
    for field in ("pressure_bar", "temperature_c", "vibration_rms_mm_s"):
        value = payload.get(field)
        if value is not None and (type(value) not in (int, float) or
                                  (isinstance(value, float) and not math.isfinite(value))):
            return None, "invalid-number"
    if not validators[version].is_valid(payload):
        return None, "schema-violation"
    if type(payload["event_time"]) is not int:
        return None, "invalid-event-time"
    tenant, site, assets = REGISTRY[delivery.gateway]
    if payload["tenant"] != tenant or payload["site"] != site or payload["asset"] not in assets:
        return None, "scope-violation"
    if type(delivery.received_at) is not int or delivery.received_at < payload["event_time"]:
        return None, "clock-violation"
    # Version migration is intentional rather than silently accepting every column.
    row = {**payload, "vibration_rms_mm_s": payload.get("vibration_rms_mm_s"),
           "available_at": delivery.received_at, "payload_sha256": payload_digest(payload)}
    return row, "accepted"


def normalize(deliveries: Iterable[Delivery]):
    """Process in trusted receipt order; a changed business event is NOT a retry."""
    from jsonschema import Draft202012Validator

    validators = {v: Draft202012Validator(s) for v, s in schemas().items()}
    accepted, dispositions = {}, []
    for delivery in sorted(deliveries, key=lambda d: d.received_at):
        row, reason = validate(delivery, validators)
        if row is not None:
            key = tuple(row[k] for k in KEY)
            previous = accepted.get(key)
            if previous is None:
                accepted[key] = row
            else:
                reason = ("duplicate" if previous["payload_sha256"] == row["payload_sha256"]
                          else "conflicting-identity")
        # Restricted bronze retains inputs under separate ACL. Avoid copying raw
        # invalid payloads into general dashboards or operational logs.
        dispositions.append(reason)
    return list(accepted.values()), dispositions


def run() -> dict:
    deliveries = make_deliveries()
    rows, reasons = normalize(deliveries)
    counts = Counter(reasons)
    assert len(rows) + sum(v for k, v in counts.items() if k != "accepted") == len(deliveries)
    return {"seed": 41, "deliveries": len(deliveries), "accepted": len(rows),
            "dispositions": dict(sorted(counts.items())),
            "old_version_null_vibration": sum(r["schema_version"] == 1 and
                                               r["vibration_rms_mm_s"] is None for r in rows),
            "tenant_counts": dict(Counter(r["tenant"] for r in rows))}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
