"""Actual local Parquet and DuckDB medallion pipeline; no external warehouse."""
from __future__ import annotations

from collections import Counter
import json
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from projects.data_engineering.contracts_lab import normalize
from projects.data_engineering.fixtures import make_deliveries, REGISTRY, START

SQL = Path(__file__).with_name("sql")


def decision_rows():
    """Fixed synthetic decision times; availability is independent of event time."""
    decisions = []
    for tenant, site, assets in REGISTRY.values():
        for asset in sorted(assets):
            for i in (0, 5, 17, 30, 60, 90, 119):
                decisions.append({"decision_id": len(decisions), "tenant": tenant,
                                  "site": site, "asset": asset,
                                  "decision_time": START + i * 60 + 5})
    return decisions


def reference_features(silver, decisions):
    """Independent slow oracle; avoids copying the SQL join into test assertions."""
    result = []
    for d in decisions:
        eligible = [s for s in silver
                    if (s["tenant"], s["site"], s["asset"]) ==
                    (d["tenant"], d["site"], d["asset"])
                    and d["decision_time"] - 600 < s["event_time"] <= d["decision_time"]
                    and s["available_at"] <= d["decision_time"]]
        pressures = [s["pressure_bar"] for s in eligible]
        temps = [s["temperature_c"] for s in eligible]
        vib = [s["vibration_rms_mm_s"] for s in eligible if s["vibration_rms_mm_s"] is not None]
        result.append((len(eligible), sum(pressures) / len(pressures) if pressures else None,
                       max(temps, default=None), sum(vib) / len(vib) if vib else None,
                       len(vib), max((s["event_time"] for s in eligible), default=None)))
    return result


def validate_dimension_intervals(rows):
    """Half-open SCD2 intervals must not overlap before joining many facts."""
    groups = {}
    for row in rows:
        assert row["valid_from"] < row["valid_to"], "invalid interval"
        groups.setdefault((row["tenant"], row["site"], row["asset"]), []).append(row)
    for group in groups.values():
        ordered = sorted(group, key=lambda r: r["valid_from"])
        if any(a["valid_to"] > b["valid_from"] for a, b in zip(ordered, ordered[1:])):
            raise ValueError("overlapping asset-dimension versions")


def operations_demo(conn):
    import pyarrow as pa

    dimensions, shifts = [], []
    for tenant, site, assets in REGISTRY.values():
        for asset in sorted(assets):
            # Only one asset moves line at day 2. Both tenants reuse local IDs.
            dimensions.append(dict(tenant=tenant, site=site, asset=asset,
                                   line="line-1", valid_from=0, valid_to=2))
            dimensions.append(dict(tenant=tenant, site=site, asset=asset,
                                   line="line-2" if asset == "pump-01" else "line-1",
                                   valid_from=2, valid_to=100))
            for day in range(4):
                shifts.append(dict(tenant=tenant, site=site, asset=asset, shift_day=day,
                                   planned_minutes=480, run_minutes=420 - day*5,
                                   ideal_cycle_seconds=60 if asset == "pump-01" else 50,
                                   units_total=360, units_good=345 - day))
    validate_dimension_intervals(dimensions)
    conn.register("asset_dimension", pa.Table.from_pylist(dimensions))
    conn.register("shift_facts", pa.Table.from_pylist(shifts))
    # A LEFT-join cardinality check catches both missing and duplicated dimensions.
    joined, matched = conn.execute("""SELECT COUNT(*), COUNT(d.asset)
        FROM shift_facts f LEFT JOIN asset_dimension d
        ON f.tenant=d.tenant AND f.site=d.site AND f.asset=d.asset
        AND f.shift_day>=d.valid_from AND f.shift_day<d.valid_to""").fetchall()[0]
    if joined != len(shifts) or matched != len(shifts):
        raise ValueError("dimension join lost or multiplied source facts")
    table = conn.sql((SQL / "operations.sql").read_text()).to_arrow_table()
    records = table.to_pylist()
    assert sum(r["total"] for r in records) == sum(r["units_total"] for r in shifts)
    return {"shift_facts": len(shifts), "historical_dimensions": len(dimensions),
            "gold_rows": len(records), "units_conserved": True, "example": {k: (float(v) if isinstance(v, Decimal) else v) for k,v in records[0].items()}}


def run(directory: Path):
    import duckdb
    import pyarrow as pa
    import pyarrow.parquet as pq
    import math

    deliveries = make_deliveries()
    # Actual JSONL bronze stored in a private temp directory; the invalid data is
    # not published to silver or gold. No durable production ACL implied here.
    bronze = directory / "bronze.jsonl"
    bronze.write_text("".join(json.dumps({"gateway": d.gateway, "received_at": d.received_at,
                                         "payload": d.payload}) + "\n" for d in deliveries))
    rows, dispositions = normalize(deliveries)
    silver_path = directory / "silver.parquet"
    pq.write_table(pa.Table.from_pylist(rows), silver_path, compression="zstd")
    conn = duckdb.connect()
    try:
        conn.register("silver", pq.read_table(silver_path))
        decisions = decision_rows()
        conn.register("decisions", pa.Table.from_pylist(decisions))
        sql = (SQL / "point_in_time.sql").read_text()
        before = perf_counter()
        gold = conn.sql(sql).to_arrow_table()
        elapsed = perf_counter() - before
        pq.write_table(gold, directory / "gold.parquet", compression="zstd")
        oracle = reference_features(rows, decisions)
        actual = gold.to_pylist()
        check_columns = ("sample_count", "mean_pressure_bar", "max_temperature_c",
                         "mean_vibration_mm_s", "vibration_count", "last_event_time")
        for result, expected in zip(actual, oracle, strict=True):
            for field, want in zip(check_columns, expected, strict=True):
                observed = result[field]
                assert (observed is None if want is None else
                        observed is not None and math.isclose(observed, want, abs_tol=1e-9))
        # Compare deliberately leaky event-time-only query, not a deployable alternative.
        leaky = conn.sql(sql.replace("AND s.available_at <= d.decision_time", "")).to_arrow_table().to_pylist()
        differences = sum(a["sample_count"] != b["sample_count"]
                          for a, b in zip(actual, leaky, strict=True))
        return {"bronze_deliveries": len(deliveries), "silver_rows": len(rows),
                "dispositions": dict(Counter(dispositions)), "gold_decisions": len(actual),
                "oracle_matches": len(actual), "event_time_only_wrong_counts": differences,
                "missing_decisions": sum(r["sample_count"] == 0 for r in actual),
                "query_seconds": elapsed,
                "file_bytes": {p.name: p.stat().st_size for p in directory.iterdir() if p.is_file()},
                "operations": operations_demo(conn)}
    finally:
        conn.close()


if __name__ == "__main__":
    with TemporaryDirectory(prefix="handbook-medallion-") as folder:
        print(json.dumps(run(Path(folder)), indent=2))
