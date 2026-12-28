"""Offline edge-to-enterprise store-and-forward with bounded persistent queue.

No industrial protocol or real device connection. Ephemeral HMAC key demonstrates
integrity of the exact message; production needs managed identities, mTLS, key
rotation and OT approval. HMAC is authentication/integrity, NOT encryption.
"""
from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path
import secrets
import sqlite3
from tempfile import TemporaryDirectory

from projects.data_engineering.fixtures import START, Delivery
from projects.data_engineering.streaming import make_event
from projects.data_engineering.contracts_lab import validate


def signed_payload(gateway, sequence, delivery, key):
    # The receipt timestamp is a synthetic trusted gateway value. Enterprise
    # ingestion also records its own durable acceptance timestamp separately.
    message=json.dumps(dict(gateway=gateway,sequence=sequence,received_at=delivery.received_at,
                            payload=delivery.payload),sort_keys=True,separators=(",",":"),allow_nan=False)
    mac=hmac.new(key,message.encode(),hashlib.sha256).hexdigest()
    return message,mac


class Edge:
    def __init__(self,path,key,capacity=3):
        if type(capacity) is not int or capacity<1:
            raise ValueError("positive queue capacity required")
        self.key=key
        self.capacity=capacity
        self.db=sqlite3.connect(path,isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript("""
           CREATE TABLE IF NOT EXISTS spool(seq INTEGER PRIMARY KEY,message TEXT,mac TEXT);
           CREATE TABLE IF NOT EXISTS counter(next_seq INTEGER NOT NULL);
           CREATE TABLE IF NOT EXISTS health(rejected_full INTEGER NOT NULL);
           INSERT INTO counter SELECT 0 WHERE NOT EXISTS(SELECT 1 FROM counter);
           INSERT INTO health SELECT 0 WHERE NOT EXISTS(SELECT 1 FROM health);
        """)

    def close(self):
        self.db.close()

    def enqueue(self,delivery):
        if delivery.gateway!="gateway-a" or validate(delivery)[0] is None:
            raise ValueError("invalid local input")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if self.db.execute("SELECT COUNT(*) FROM spool").fetchone()[0]>=self.capacity:
                # Never evict data silently. Caller must alarm and account for
                # missing samples. Never block independent PLC/safety controls.
                self.db.execute("UPDATE health SET rejected_full=rejected_full+1")
                self.db.commit()
                return False
            seq=self.db.execute("SELECT next_seq FROM counter").fetchone()[0]
            msg,mac=signed_payload(delivery.gateway,seq,delivery,self.key)
            self.db.execute("INSERT INTO spool VALUES(?,?,?)",(seq,msg,mac))
            self.db.execute("UPDATE counter SET next_seq=next_seq+1")
            self.db.commit()
            return True
        except BaseException:
            self.db.rollback()
            raise

    def pending(self):
        return self.db.execute("SELECT seq,message,mac FROM spool ORDER BY seq").fetchall()

    def acknowledge(self, sequence, accepted_digest):
        # Ack must refer to exact pending content, after durable receiver commit.
        row=self.db.execute("SELECT message FROM spool WHERE seq=?",(sequence,)).fetchone()
        if not row or not hmac.compare_digest(hashlib.sha256(row[0].encode()).hexdigest(),accepted_digest):
            raise ValueError("unmatched acknowledgement")
        self.db.execute("DELETE FROM spool WHERE seq=?",(sequence,))


class Sink:
    def __init__(self,path,key):
        self.key=key
        self.db=sqlite3.connect(path,isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""CREATE TABLE IF NOT EXISTS inbox(
            gateway TEXT,seq INTEGER,digest TEXT,tenant TEXT,site TEXT,asset TEXT,event_id TEXT,accepted_at INTEGER,
            PRIMARY KEY(gateway,seq),UNIQUE(tenant,site,asset,event_id))""")

    def close(self):
        self.db.close()

    def accept(self,message,mac,now):
        if len(message.encode())>8192:
            raise ValueError("oversize envelope")
        expected=hmac.new(self.key,message.encode(),hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected,mac):
            raise PermissionError("invalid integrity tag")
        body=json.loads(message)
        seq=body["sequence"]
        if body["gateway"]!="gateway-a" or type(seq) is not int or seq<0:
            raise PermissionError("unexpected identity or sequence")
        row,_=validate(Delivery(body["gateway"],body["received_at"],body["payload"]))
        if row is None or type(now) is not int or now<row["available_at"]:
            raise ValueError("invalid trusted receipt or contract")
        digest=hashlib.sha256(message.encode()).hexdigest()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            prior=self.db.execute("SELECT digest FROM inbox WHERE gateway=? AND seq=?",(body["gateway"],seq)).fetchone()
            if prior is not None:
                if not hmac.compare_digest(prior[0],digest):
                    raise ValueError("sequence reused")
                outcome="duplicate-ack"
            else:
                self.db.execute("INSERT INTO inbox VALUES(?,?,?,?,?,?,?,?)",
                                (body["gateway"],seq,digest,row["tenant"],row["site"],row["asset"],row["event_id"],now))
                outcome="committed"
            self.db.commit()
            return digest,outcome
        except BaseException:
            self.db.rollback()
            raise


def run():
    with TemporaryDirectory(prefix="handbook-edge-") as tmp:
        key=secrets.token_bytes(32)  # ephemeral per run, never log or commit
        edge_path,sink_path=Path(tmp)/"edge.sqlite",Path(tmp)/"sink.sqlite"
        edge,sink=Edge(edge_path,key),Sink(sink_path,key)
        try:
            events=[make_event("gateway-a",f"e{i}",i*10) for i in range(4)]
            flags=[edge.enqueue(d) for d in events]
            assert flags==[True,True,True,False]
            seq,msg,mac=edge.pending()[0]
            try: sink.accept(msg.replace('"e0"','"evil"'),mac,START+100)
            except PermissionError: tamper_denied=True
            else: raise AssertionError("tamper not detected")
            sink.accept(msg,mac,START+100)  # commit occurred; acknowledgement lost
            edge.close()
            sink.close()
            edge,sink=Edge(edge_path,key),Sink(sink_path,key)
            acks=[]
            for seq,msg,mac in edge.pending():
                digest,status=sink.accept(msg,mac,START+200)
                edge.acknowledge(seq,digest)
                acks.append(status)
            assert not edge.pending() and acks==["duplicate-ack","committed","committed"]
            accepted=sink.db.execute("SELECT seq,accepted_at FROM inbox ORDER BY seq").fetchall()
            assert accepted==[(0,START+100),(1,START+200),(2,START+200)]
            return {"enqueue_results":flags,"full_queue_rejected":edge.db.execute("SELECT rejected_full FROM health").fetchone()[0],
                    "tamper_denied":tamper_denied,"restart_ack_results":acks,
                    "unique_sink_records":len(accepted),"pending_after_ack":len(edge.pending()),
                    "first_durable_accept_offsets_seconds":[ts-START for _,ts in accepted]}
        finally:
            edge.close()
            sink.close()


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
