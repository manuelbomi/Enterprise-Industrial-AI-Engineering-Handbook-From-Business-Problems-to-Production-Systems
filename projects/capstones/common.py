"""Reusable local advisory boundary and comparison metrics.

An advisory record is NOT approval or execution. The fixture's trusted scope is
supplied by the caller; real identity must come from authenticated infrastructure.
SQLite provides local durability, not a cross-system exactly-once guarantee.
"""
from contextlib import closing
from pathlib import Path
import hashlib
import json
import sqlite3
import tempfile
import time
import numpy as np
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from projects.mlops.lifecycle import decision_cost

ACTIONS={"maintenance-review","quality-review","purchase-proposal","supplier-review",
         "lifecycle-review","warehouse-review","platform-review"}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",",":"), allow_nan=False)


class AdvisoryLedger:
    def __init__(self, path):
        self.path=path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS advisory (
                scope TEXT NOT NULL, event_id TEXT NOT NULL, kind TEXT NOT NULL,
                model TEXT NOT NULL, payload TEXT NOT NULL, digest TEXT NOT NULL,
                state TEXT NOT NULL CHECK(state='PENDING_HUMAN_REVIEW'),
                PRIMARY KEY(scope,event_id,kind))""")

    def propose(self, *, scope, event_id, kind, model, payload):
        if (not all(isinstance(x,str) and 0<len(x)<=128 for x in (scope,event_id,model))
                or kind not in ACTIONS or not isinstance(payload,dict)):
            raise ValueError("invalid advisory envelope")
        content=canonical(payload)
        if len(content.encode())>16384:
            raise ValueError("oversized advisory")
        digest=hashlib.sha256(canonical([scope,event_id,kind,model,payload]).encode()).hexdigest()
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("BEGIN IMMEDIATE")
            existing=db.execute("SELECT digest FROM advisory WHERE scope=? AND event_id=? AND kind=?",
                                (scope,event_id,kind)).fetchone()
            if existing:
                if existing[0]!=digest:
                    raise ValueError("same event identity, different proposal: quarantine")
                return "duplicate"
            db.execute("INSERT INTO advisory VALUES(?,?,?,?,?,?,'PENDING_HUMAN_REVIEW')",
                       (scope,event_id,kind,model,content,digest))
            return "pending"

    def count(self, scope):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT COUNT(*) FROM advisory WHERE scope=?",(scope,)).fetchone()[0]


def metric(y, probability, threshold, fp_cost, fn_cost):
    y=np.asarray(y); p=np.asarray(probability,dtype=float)
    if (y.ndim!=1 or y.shape!=p.shape or not len(y) or not np.isin(y,[0,1]).all()
            or not np.isfinite(p).all() or np.any((p<0)|(p>1)) or not 0<=threshold<=1):
        raise ValueError("invalid aligned binary evaluation")
    d=(p>=threshold).astype(int)
    tp=int(np.sum((y==1)&(d==1))); fp=int(np.sum((y==0)&(d==1))); fn=int(np.sum((y==1)&(d==0)))
    return {"n":len(y),"threshold":float(threshold),"prevalence":float(y.mean()),
            "precision":tp/(tp+fp) if tp+fp else None,"recall":tp/(tp+fn) if tp+fn else None,
            "ap":float(average_precision_score(y,p)) if len(set(y))==2 else None,
            "roc_auc":float(roc_auc_score(y,p)) if len(set(y))==2 else None,
            "brier":float(brier_score_loss(y,p)),"reviews":int(d.sum()),
            "fp":fp,"fn":fn,"error_cost_usd":decision_cost(y.tolist(),d.tolist(),fp_cost,fn_cost)}


def choose_threshold(y, probabilities, fp_cost, fn_cost):
    """Freeze threshold on validation only; no thresholds selected on holdout."""
    return min(np.linspace(.05,.95,19),
               key=lambda t:metric(y,probabilities,t,fp_cost,fn_cost)["error_cost_usd"])


def write_reviews(name, kind, rows, version):
    """One durable batch of advisory proposals, including idempotent retry."""
    with tempfile.TemporaryDirectory() as tmp:
        ledger=AdvisoryLedger(Path(tmp)/"reviews.db")
        rows=list(rows)
        for key,payload in rows:
            ledger.propose(scope=name,event_id=str(key),kind=kind,model=version,payload=payload)
        replay=0
        for key,payload in rows:
            replay+=ledger.propose(scope=name,event_id=str(key),kind=kind,model=version,payload=payload)=="duplicate"
        return {"pending_human_review":ledger.count(name),"deduplicated_retries":replay,
                "external_actions":0}


def emit(run):
    start=time.perf_counter()
    result=run()
    result["local_wall_seconds"]=time.perf_counter()-start
    print(json.dumps(result,indent=2,allow_nan=False))


class TelemetryInbox:
    """Durable bounded-window transport analogue (NOT Kafka).

    One packet is an already acquired, past-only synthetic window. Store the
    acquisition and availability timestamps separately, and reject conflicts.
    No actual broker/instrument or timestamp synchronization claim.
    """
    def __init__(self,path,scope):
        self.path,self.scope=path,scope
        if not isinstance(scope,str) or not scope:raise ValueError("scope required")
        with closing(sqlite3.connect(path)) as db,db:
            db.execute("""CREATE TABLE IF NOT EXISTS packets(
            scope TEXT, asset TEXT, end_day INTEGER, available_day INTEGER, payload TEXT,
            PRIMARY KEY(scope,asset,end_day))""")

    def append(self,scope,asset,end_day,available_day,payload):
        if (scope!=self.scope or not isinstance(asset,str) or not asset
                or type(end_day) is not int or type(available_day) is not int
                or available_day<end_day or not isinstance(payload,dict)):
            raise ValueError("invalid window scope or timing")
        body=canonical(payload)
        if len(body.encode())>65536:raise ValueError("packet exceeds bound")
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("BEGIN IMMEDIATE")
            old=db.execute("SELECT available_day,payload FROM packets WHERE scope=? AND asset=? AND end_day=?",
                           (scope,asset,end_day)).fetchone()
            if old is not None:
                if old!=(available_day,body):raise ValueError("conflicting packet")
                return "duplicate"
            db.execute("INSERT INTO packets VALUES(?,?,?,?,?)",(scope,asset,end_day,available_day,body))
            return "accepted"

    def as_of(self,scope,asset,end_day,cutoff):
        if scope!=self.scope or cutoff<end_day:raise ValueError("invalid scope or cutoff")
        with closing(sqlite3.connect(self.path)) as db:
            row=db.execute("SELECT payload FROM packets WHERE scope=? AND asset=? AND end_day=? AND available_day<=?",
                           (scope,asset,end_day,cutoff)).fetchone()
        if row is None:raise ValueError("abstain: missing or unavailable window")
        return json.loads(row[0])
