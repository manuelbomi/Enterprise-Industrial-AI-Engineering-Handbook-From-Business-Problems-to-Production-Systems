"""Transactional, local event-time window processor with durable offset and state.

This is an educational broker/processor analogue, not Kafka/Flink. Window,
deduplication, receipt ledger, watermark and source progress share a SQLite
transaction. The fixture intentionally uses two partitions and no idle timeout.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from projects.data_engineering.cdc import SimulatedCrash
from projects.data_engineering.contracts_lab import KEY, validate
from projects.data_engineering.fixtures import Delivery, START


class WindowProcessor:
    def __init__(self, path, width=60, allowed_lateness=30):
        if type(width) is not int or width <= 0 or type(allowed_lateness) is not int or allowed_lateness < 0:
            raise ValueError("invalid window policy")
        self.width, self.allowed_lateness = width, allowed_lateness
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS config(width INTEGER, lateness INTEGER);
            CREATE TABLE IF NOT EXISTS progress(partition TEXT PRIMARY KEY,next_offset INTEGER,max_event INTEGER);
            CREATE TABLE IF NOT EXISTS receipts(partition TEXT,offset INTEGER,digest TEXT,status TEXT,
                PRIMARY KEY(partition,offset));
            CREATE TABLE IF NOT EXISTS identities(tenant TEXT,site TEXT,asset TEXT,event_id TEXT,digest TEXT,
                PRIMARY KEY(tenant,site,asset,event_id));
            CREATE TABLE IF NOT EXISTS windows(tenant TEXT,site TEXT,asset TEXT,bucket INTEGER,
                count INTEGER,total REAL, PRIMARY KEY(tenant,site,asset,bucket));
            CREATE TABLE IF NOT EXISTS final(tenant TEXT,site TEXT,asset TEXT,bucket INTEGER,
                count INTEGER,mean REAL, PRIMARY KEY(tenant,site,asset,bucket));
        """)
        # Check policy at restart: changing window semantics requires a new checkpoint.
        existing = self.db.execute("SELECT * FROM config").fetchone()
        if existing is None:
            self.db.execute("INSERT INTO config VALUES(?,?)",(width,allowed_lateness))
        elif existing != (width,allowed_lateness):
            self.db.close()
            raise ValueError("checkpoint policy mismatch")
        for name in ("gateway-a","gateway-b"):
            self.db.execute("INSERT OR IGNORE INTO progress VALUES(?,0,NULL)",(name,))

    def close(self):
        self.db.close()

    def watermark(self):
        maxima = [r[0] for r in self.db.execute("SELECT max_event FROM progress").fetchall()]
        # An unseen/lagging partition must not be presumed complete. A production
        # idleness policy must be separately approved and monitored.
        return None if any(v is None for v in maxima) else min(maxima) - self.allowed_lateness

    def process(self, partition, offset, delivery, crash=False):
        if partition not in ("gateway-a","gateway-b") or type(offset) is not int or offset < 0:
            raise ValueError("unknown partition/offset")
        digest = hashlib.sha256(json.dumps(asdict(delivery),sort_keys=True).encode()).hexdigest()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            next_offset, maximum = self.db.execute("SELECT next_offset,max_event FROM progress WHERE partition=?",
                                                   (partition,)).fetchone()
            if offset < next_offset:
                prior = self.db.execute("SELECT digest FROM receipts WHERE partition=? AND offset=?",
                                        (partition,offset)).fetchone()
                if prior != (digest,):
                    raise ValueError("conflicting source offset")
                self.db.commit()
                return "replayed-offset"
            if offset != next_offset:
                raise ValueError("offset gap")
            row, status = validate(delivery)
            if delivery.gateway != partition:
                row,status = None,"partition-scope"
            previous_watermark = self.watermark()
            if row is not None:
                key = tuple(row[k] for k in KEY)
                seen = self.db.execute("""SELECT digest FROM identities
                    WHERE tenant=? AND site=? AND asset=? AND event_id=?""", key).fetchone()
                if seen:
                    status = "duplicate" if seen[0] == row["payload_sha256"] else "conflicting-identity"
                else:
                    self.db.execute("INSERT INTO identities VALUES(?,?,?,?,?)",(*key,row["payload_sha256"]))
                    if previous_watermark is not None and row["event_time"] <= previous_watermark:
                        status = "late-for-reconciliation"
                    else:
                        status = "accepted"
                        bucket = row["event_time"] // self.width * self.width
                        self.db.execute("""INSERT INTO windows VALUES(?,?,?,?,1,?)
                            ON CONFLICT(tenant,site,asset,bucket) DO UPDATE SET
                            count=count+1,total=total+excluded.total""",(*key[:3],bucket,row["pressure_bar"]))
                        maximum = max(row["event_time"], maximum if maximum is not None else row["event_time"])
            self.db.execute("INSERT INTO receipts VALUES(?,?,?,?)",(partition,offset,digest,status))
            self.db.execute("UPDATE progress SET next_offset=?,max_event=? WHERE partition=?",
                            (offset+1,maximum,partition))
            watermark = self.watermark()
            if watermark is not None:
                # Finalize only half-open windows whose right endpoint is behind
                # the frontier. Atomically materialize and remove open state.
                self.db.execute("""INSERT INTO final SELECT tenant,site,asset,bucket,count,total/count
                    FROM windows WHERE bucket+?<=?""",(self.width,watermark))
                self.db.execute("DELETE FROM windows WHERE bucket+?<=?",(self.width,watermark))
            if crash:
                raise SimulatedCrash("after state and offset write, before commit")
            self.db.commit()
            return status
        except BaseException:
            self.db.rollback()
            raise

    def output(self):
        return self.db.execute("SELECT * FROM final ORDER BY tenant,site,asset,bucket").fetchall()


def make_event(gateway, event_id, seconds, pressure=100, receipt=None):
    tenant = "division-a" if gateway == "gateway-a" else "division-b"
    return Delivery(gateway, START+(receipt if receipt is not None else seconds+5),
                    dict(schema_version=1,event_id=event_id,tenant=tenant,site="plant-1",asset="pump-01",
                         event_time=START+seconds,pressure_bar=pressure,temperature_c=50))


def fixture():
    a,b = "gateway-a","gateway-b"
    return [
        (a,0,make_event(a,"e1",10,100)), (b,0,make_event(b,"e1",12,200)),
        (a,1,make_event(a,"e2",50,110)), (a,2,make_event(a,"e3",30,120,receipt=56)),
        (a,3,make_event(a,"e4",100,130)), (b,1,make_event(b,"e2",100,210)),
        (a,4,make_event(a,"late",20,140,receipt=110)),
        (a,5,make_event(a,"e2",50,110,receipt=111)),
        (a,6,make_event(a,"e5",180,140)), (b,2,make_event(b,"e3",180,220)),
    ]


def run():
    with TemporaryDirectory(prefix="handbook-stream-") as tmp:
        path=Path(tmp)/"state.sqlite"
        p=WindowProcessor(path)
        events=fixture()
        dispositions=[p.process(*e) for e in events[:5]]
        try:
            p.process(*events[5],crash=True)
        except SimulatedCrash:
            pass
        assert p.watermark() == START-18 and not p.output()
        p.close()
        p=WindowProcessor(path)
        try:
            dispositions.extend(p.process(*e) for e in events[5:])
            output=p.output()
            assert len(output)==4
            assert [(r[0],r[3]-START,r[4],r[5]) for r in output]==[
                ("division-a",0,3,110.0),("division-a",60,1,130.0),
                ("division-b",0,1,200.0),("division-b",60,1,210.0)]
            replay=[p.process(*e) for e in events]
            assert p.output()==output
            return {"events":len(events),"dispositions":dispositions,"replays":replay,
                    "finalized_windows":output,"watermark_offset_seconds":p.watermark()-START,
                    "open_windows":p.db.execute("SELECT COUNT(*) FROM windows").fetchone()[0]}
        finally:
            p.close()


if __name__ == "__main__":
    print(json.dumps(run(),indent=2))
