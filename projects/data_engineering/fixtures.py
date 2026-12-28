"""Deterministic fictional assets. No real plant IDs, measurements or safety thresholds."""
from __future__ import annotations

from dataclasses import dataclass
import random

START = 1_767_225_600  # 2026-01-01 UTC, seconds; use explicit units throughout.
REGISTRY = {
    "gateway-a": ("division-a", "plant-1", {"pump-01", "pump-02"}),
    "gateway-b": ("division-b", "plant-1", {"pump-01", "pump-02"}),
}


@dataclass(frozen=True)
class Delivery:
    # In production these first three fields come from authenticated ingestion,
    # not the JSON body supplied by the device.
    gateway: str
    received_at: int
    payload: dict


def make_deliveries(seed: int = 41, samples: int = 120, inject_faults: bool = True) -> list[Delivery]:
    """Four assets at one-minute intervals, with known fault injections."""
    if samples < 10:
        raise ValueError("need at least 10 samples")
    rng = random.Random(seed)
    deliveries = []
    for gateway, (tenant, site, assets) in REGISTRY.items():
        for asset in sorted(assets):
            for i in range(samples):
                time = START + i * 60
                payload = {
                    "schema_version": 1 if i < samples // 2 else 2,
                    "event_id": f"evt-{i:05d}",  # Intentionally NOT globally unique.
                    "tenant": tenant, "site": site, "asset": asset,
                    "event_time": time,
                    "pressure_bar": round(130 + rng.gauss(0, 3) + i * .04, 3),
                    "temperature_c": round(55 + rng.gauss(0, 1), 3),
                }
                if payload["schema_version"] == 2:
                    payload["vibration_rms_mm_s"] = round(3 + rng.random(), 3)
                # The event exists earlier than its actual availability; a future
                # training join must not silently use the delayed arrival.
                latency = 180 if i % 17 == 0 else rng.randint(1, 18)
                deliveries.append(Delivery(gateway, time + latency, payload))
    if not inject_faults:
        return sorted(deliveries, key=lambda d: d.received_at)
    first = deliveries[1]
    deliveries.extend([
        Delivery(first.gateway, first.received_at + 10, dict(first.payload)),
        Delivery(first.gateway, first.received_at + 11, {**first.payload, "pressure_bar": 300}),
        Delivery("gateway-a", START + 100, {**first.payload, "event_id": "bad-scope", "tenant": "division-b"}),
        Delivery(first.gateway, START + 100, {**first.payload, "event_id": "bad-unit-range", "pressure_bar": 900}),
        Delivery(first.gateway, START + 100, {**first.payload, "event_id": "bad-time", "event_time": START + 500}),
        Delivery(first.gateway, START + 100, {**first.payload, "event_id": "bad-version", "schema_version": 99}),
        Delivery("unknown", START + 100, {**first.payload, "event_id": "bad-device"}),
    ])
    return sorted(deliveries, key=lambda d: d.received_at)
