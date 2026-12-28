"""Transactional SQLite CDC consumer: replay, version ordering, tombstones, crash.

SQLite is an actual durable sink here. The source log is a bounded fixture,
not Debezium/Kafka or a production database log reader.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import sqlite3
from tempfile import TemporaryDirectory
from pathlib import Path


@dataclass(frozen=True)
class Change:
    partition: str  # trusted source partition, one per tenant in fixture
    offset: int
    tenant: str
    order_id: str
    version: int   # per-record version from authoritative source, not event time
    operation: str  # upsert/delete
    quantity: int | None


class SimulatedCrash(RuntimeError):
    """Only injected within a local test transaction."""


class Mirror:
    def __init__(self, filename):
        self.db = sqlite3.connect(filename, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS progress(partition TEXT PRIMARY KEY, next_offset INTEGER NOT NULL);
          CREATE TABLE IF NOT EXISTS receipts(partition TEXT, offset INTEGER, digest TEXT NOT NULL,
            PRIMARY KEY(partition,offset));
          CREATE TABLE IF NOT EXISTS orders(tenant TEXT, order_id TEXT, version INTEGER NOT NULL,
            deleted INTEGER NOT NULL, quantity INTEGER, PRIMARY KEY(tenant,order_id));
        """)

    def close(self):
        self.db.close()

    def next_offset(self, partition):
        row = self.db.execute("SELECT next_offset FROM progress WHERE partition=?", (partition,)).fetchone()
        return row[0] if row else 0

    def apply(self, change: Change, crash=False):
        # Never rely on an untrusted payload tenant to choose its destination.
        if (change.partition not in ("A","B") or change.tenant != change.partition or
            not isinstance(change.order_id,str) or not change.order_id or
            type(change.offset) is not int or change.offset < 0 or
            type(change.version) is not int or change.version < 1 or
            change.operation not in ("upsert","delete") or
            (change.operation == "upsert" and (type(change.quantity) is not int or change.quantity < 0)) or
            (change.operation == "delete" and change.quantity is not None)):
            raise ValueError("invalid CDC envelope")
        fingerprint = hashlib.sha256(json.dumps(asdict(change), sort_keys=True).encode()).hexdigest()
        self.db.execute("BEGIN IMMEDIATE")  # Serialize writer and offset/read/modify/write.
        try:
            expected = self.next_offset(change.partition)
            if change.offset < expected:
                known = self.db.execute("SELECT digest FROM receipts WHERE partition=? AND offset=?",
                                        (change.partition,change.offset)).fetchone()
                if known != (fingerprint,):
                    raise ValueError("offset reused or receipt unavailable")
                self.db.commit()
                return "replayed-offset"
            if change.offset != expected:
                raise ValueError("source offset gap; stop and reconcile")
            prior = self.db.execute("SELECT version,deleted,quantity FROM orders WHERE tenant=? AND order_id=?",
                                    (change.tenant,change.order_id)).fetchone()
            desired = (change.version, int(change.operation == "delete"), change.quantity)
            if prior and prior[0] > change.version:
                outcome = "stale-version"
            elif prior and prior[0] == change.version:
                if tuple(prior) != desired:
                    raise ValueError("version conflict")
                outcome = "same-version"
            else:
                self.db.execute("""INSERT INTO orders VALUES(?,?,?,?,?)
                    ON CONFLICT(tenant,order_id) DO UPDATE SET
                    version=excluded.version,deleted=excluded.deleted,quantity=excluded.quantity""",
                    (change.tenant,change.order_id,*desired))
                outcome = "applied"
            self.db.execute("INSERT INTO receipts VALUES(?,?,?)",
                            (change.partition,change.offset,fingerprint))
            self.db.execute("""INSERT INTO progress VALUES(?,?)
                ON CONFLICT(partition) DO UPDATE SET next_offset=excluded.next_offset""",
                (change.partition,change.offset+1))
            if crash:
                raise SimulatedCrash("after mutations, before commit")
            self.db.commit()
            return outcome
        except BaseException:
            self.db.rollback()
            raise

    def all_rows(self):
        return self.db.execute("SELECT * FROM orders ORDER BY tenant,order_id").fetchall()

    def live(self, tenant):
        # Simulated authorized caller has already been checked upstream.
        return self.db.execute("""SELECT order_id,quantity FROM orders
            WHERE tenant=? AND deleted=0 ORDER BY order_id""", (tenant,)).fetchall()


def changes():
    return [
        Change("A",0,"A","po-1",1,"upsert",20),
        Change("B",0,"B","po-1",1,"upsert",99),
        Change("A",1,"A","po-1",2,"upsert",25),
        Change("A",2,"A","po-1",3,"delete",None),
        Change("A",3,"A","po-1",2,"upsert",25),  # stale event cannot resurrect deleted row
        Change("A",4,"A","po-2",1,"upsert",8),
        Change("B",1,"B","po-1",2,"upsert",100),
    ]


def run():
    with TemporaryDirectory(prefix="handbook-cdc-") as tmp:
        path = Path(tmp)/"mirror.sqlite"
        log = changes()
        m = Mirror(path)
        initial = [m.apply(c) for c in log[:2]]
        try:
            m.apply(log[2], crash=True)
        except SimulatedCrash:
            pass
        assert m.next_offset("A") == 1 and m.live("A") == [("po-1",20)]
        m.close()
        m = Mirror(path)  # actual database reopened following injected rollback
        try:
            after = [m.apply(c) for c in log[2:]]
            state = m.all_rows()
            replay = [m.apply(c) for c in log]
            assert state == m.all_rows()
            assert m.live("A") == [("po-2",8)] and m.live("B") == [("po-1",100)]
            return {"source_records": len(log), "initial": initial, "after_restart": after,
                    "full_replay": replay, "persisted_rows": state, "live_A": m.live("A"),
                    "live_B": m.live("B"), "next_offsets": {p:m.next_offset(p) for p in ("A","B")}}
        finally:
            m.close()


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
