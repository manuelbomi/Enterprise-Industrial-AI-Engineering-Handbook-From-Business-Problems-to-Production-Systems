"""Local simulation of event-time telemetry processing, not Kafka/Flink runtime.

Input events represent a normalized CAN/J1939/MQTT gateway output. No physical
bus messages are sent and no proprietary CAN decoder is assumed.
"""
from dataclasses import dataclass
import json
import math

SCHEMA_VERSION = "vibration-v1"


@dataclass(frozen=True)
class Reading:
    event_id: str           # stable unique identifier from gateway
    asset_id: str
    timestamp_ms: int       # UTC epoch milliseconds, NOT arrival clock
    acceleration_m_s2: float
    schema_version: str = SCHEMA_VERSION


class EventWindows:
    """One partition, fixed tumbling windows, bounded event-time lateness.

    Maintain event IDs until their window is emitted; later duplicates arrive
    behind the watermark and are dropped. In a broker-backed system persist
    both watermark and state, use partition-aware idleness and sink upserts.
    """
    def __init__(self, width_ms=1000, lateness_ms=200):
        if width_ms <= 0 or lateness_ms < 0:
            raise ValueError("Invalid window width or lateness")
        self.width = width_ms
        self.lateness = lateness_ms
        self.max_time = None
        self.windows = {}
        self.late = 0
        self.duplicates = 0
        self.rejected = 0

    def push(self, event: Reading):
        # Reject malformed inputs without advancing the event-time watermark.
        if (event.schema_version != SCHEMA_VERSION or not event.asset_id or not event.event_id
                or type(event.timestamp_ms) is not int or event.timestamp_ms < 0
                or type(event.acceleration_m_s2) not in (int, float)
                or not math.isfinite(event.acceleration_m_s2)
                or abs(event.acceleration_m_s2) > 500):
            self.rejected += 1
            return []
        start = event.timestamp_ms//self.width*self.width
        watermark = None if self.max_time is None else self.max_time-self.lateness
        if watermark is not None and start+self.width <= watermark:
            self.late += 1
            return []
        self.max_time = event.timestamp_ms if self.max_time is None else max(self.max_time, event.timestamp_ms)
        key = (event.asset_id, start)
        records = self.windows.setdefault(key, {})
        if event.event_id in records:
            self.duplicates += 1
        else:
            records[event.event_id] = event.acceleration_m_s2
        watermark = self.max_time-self.lateness
        emitted = []
        for key in sorted(self.windows):
            asset, begin = key
            if begin+self.width <= watermark:
                values = list(self.windows.pop(key).values())
                # Irregularly sampled readings: sample RMS, not time-weighted
                # power or FFT. Count and missingness are part of the contract.
                emitted.append({"asset_id": asset, "start_ms": begin,
                                "end_ms": begin+self.width, "sample_count": len(values),
                                "sample_rms_m_s2": math.sqrt(sum(x*x for x in values)/len(values)),
                                "schema_version": SCHEMA_VERSION})
        return emitted


def run():
    processor = EventWindows()
    events = [Reading("a", "pump-1", 1100, 3.), Reading("b", "pump-1", 1600, 4.),
              Reading("a", "pump-1", 1100, 3.), Reading("c", "pump-1", 2200, 5.),
              Reading("d", "pump-1", 1500, 2.), Reading("e", "pump-1", 2300, float("nan"))]
    output = []
    for event in events:
        output.extend(processor.push(event))
    return {"emitted": output, "late": processor.late, "duplicate": processor.duplicates,
            "invalid": processor.rejected, "open_windows": len(processor.windows)}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
