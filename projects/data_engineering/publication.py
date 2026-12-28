"""Versioned, quality-gated local data product publication and rollback.

This pedagogical catalog enforces app-side scope using simulated trusted principals.
It is not IAM, cryptographic signing, an independent approval service or a substitute
for warehouse/object-store authorization. A privileged SQLite writer can bypass it.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from projects.data_engineering.contracts_lab import normalize
from projects.data_engineering.fixtures import make_deliveries, START, Delivery


@dataclass(frozen=True)
class Principal:
    subject: str
    tenant: str
    role: str  # filled by trusted identity system in real deployment, not request JSON


def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


class Catalog:
    def __init__(self,path):
        self.db=sqlite3.connect(path,isolation_level=None)
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS versions(tenant TEXT, version TEXT, body TEXT, digest TEXT,
            quality_ok INTEGER NOT NULL, producer TEXT, expires_at INTEGER NOT NULL,
            PRIMARY KEY(tenant,version));
          CREATE TABLE IF NOT EXISTS approvals(tenant TEXT,version TEXT,digest TEXT,reviewer TEXT,
            PRIMARY KEY(tenant,version));
          CREATE TABLE IF NOT EXISTS active(tenant TEXT PRIMARY KEY,version TEXT,generation INTEGER);
          CREATE TABLE IF NOT EXISTS audit(tenant TEXT,version TEXT,operator TEXT,action TEXT,generation INTEGER);
        """)

    def close(self):
        self.db.close()

    def stage(self, actor: Principal, version, deliveries: list[Delivery], expected, expires_at, now):
        if actor.role!="producer" or not version or type(expected) is not int or expected<=0 or expires_at<=now:
            raise PermissionError("invalid stage request")
        # Scope is checked even for invalid records. A foreign payload must not be
        # persisted into this tenant's candidate, audit or data product.
        if any(d.payload.get("tenant")!=actor.tenant for d in deliveries):
            raise PermissionError("mixed tenant input")
        rows,reasons=normalize(deliveries)
        # A duplicate with identical payload is acceptable under a replay policy;
        # conflicting identity, invalid or unauthorized payload, missing/extra
        # records or future availability prevent this example's publication.
        invalid=sum(r not in ("accepted","duplicate") for r in reasons)
        passed=(len(rows)==expected and invalid==0 and
                all(r["tenant"]==actor.tenant and r["available_at"]<=now for r in rows))
        body=canonical({"tenant":actor.tenant,"version":version,"contract_version":2,
                        "input_digest":sha(canonical([asdict(d) for d in deliveries])),
                        "rows":rows,"expected_rows":expected,"invalid":invalid,
                        "quality_ok":passed,"expires_at":expires_at})
        digest=sha(body)
        # Immutable insert, no replace: version ID cannot be reused with new data.
        self.db.execute("INSERT INTO versions VALUES(?,?,?,?,?,?,?)",
                        (actor.tenant,version,body,digest,int(passed),actor.subject,expires_at))
        return digest,passed

    def approve(self, actor, version, expected_digest, now):
        if actor.role!="steward":
            raise PermissionError("requires steward")
        row=self.db.execute("SELECT body,digest,quality_ok,producer,expires_at FROM versions WHERE tenant=? AND version=?",
                            (actor.tenant,version)).fetchone()
        if not row or row[1]!=expected_digest or sha(row[0])!=expected_digest or not row[2] or row[3]==actor.subject or row[4]<=now:
            raise PermissionError("quality, integrity, expiry or independent reviewer check failed")
        self.db.execute("INSERT INTO approvals VALUES(?,?,?,?)",(actor.tenant,version,expected_digest,actor.subject))

    def activate(self, actor, version, expected_generation, now):
        """CAS promotion or rollback; approvals are to exact immutable version digest."""
        if actor.role!="operator":
            raise PermissionError("requires operator")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            approved=self.db.execute("""SELECT v.body,v.digest,v.expires_at,v.quality_ok,a.digest
                FROM versions v JOIN approvals a USING(tenant,version)
                WHERE v.tenant=? AND v.version=?""",(actor.tenant,version)).fetchone()
            if not approved or approved[2]<=now or not approved[3] or approved[1]!=approved[4] or sha(approved[0])!=approved[1]:
                raise PermissionError("no valid approved version")
            current=self.db.execute("SELECT version,generation FROM active WHERE tenant=?",(actor.tenant,)).fetchone()
            generation=current[1] if current else 0
            if generation!=expected_generation:
                raise ValueError("stale generation: reread catalog before promoting")
            self.db.execute("""INSERT INTO active VALUES(?,?,?) ON CONFLICT(tenant)
                             DO UPDATE SET version=excluded.version,generation=excluded.generation""",
                            (actor.tenant,version,generation+1))
            self.db.execute("INSERT INTO audit VALUES(?,?,?,?,?)",
                            (actor.tenant,version,actor.subject,"activate",generation+1))
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def read(self, actor, now):
        if actor.role!="consumer":
            raise PermissionError("requires consumer")
        row=self.db.execute("""SELECT v.body,v.digest,v.expires_at,a.generation,ap.digest
            FROM versions v JOIN active a USING(tenant,version) JOIN approvals ap USING(tenant,version)
            WHERE v.tenant=?""",(actor.tenant,)).fetchone()
        if not row or row[2]<=now or row[1]!=row[4] or sha(row[0])!=row[1]:
            raise PermissionError("no fresh intact approved data product; abstain")
        product=json.loads(row[0])
        if product["tenant"]!=actor.tenant or any(r["tenant"]!=actor.tenant for r in product["rows"]):
            raise PermissionError("invalid scoped content")
        return product["version"],row[3],product["rows"]


def run():
    with TemporaryDirectory(prefix="handbook-publication-") as tmp:
        cat=Catalog(Path(tmp)/"catalog.sqlite")
        try:
            tenant="division-a"
            prod=Principal("engineer",tenant,"producer")
            review=Principal("steward",tenant,"steward")
            ops=Principal("operator",tenant,"operator")
            consumer=Principal("analyst",tenant,"consumer")
            other=Principal("analyst-b","division-b","consumer")
            # Start with explicitly clean generated inputs; inject the retry and
            # conflict as separate test cases, never filter invalid live data.
            good=[d for d in make_deliveries(samples=10,inject_faults=False)
                  if d.gateway=="gateway-a"]
            good.append(Delivery(good[0].gateway,good[0].received_at+1,dict(good[0].payload)))
            now=START+1000
            hash1,pass1=cat.stage(prod,"v1",good,20,now+600,now)
            assert pass1
            cat.approve(review,"v1",hash1,now)
            cat.activate(ops,"v1",0,now)
            # Corrupt the next candidate: existing last-known-good is not overwritten.
            bad=list(good)+[Delivery(good[0].gateway,now,{**good[0].payload,"pressure_bar":300})]
            hash2,pass2=cat.stage(prod,"bad",bad,20,now+600,now)
            assert not pass2
            denied=0
            for attempt in [lambda:cat.approve(review,"bad",hash2,now),
                            lambda:cat.read(other,now),
                            lambda:cat.read(consumer,now+600),
                            lambda:cat.approve(Principal("engineer",tenant,"steward"),"v1",hash1,now),
                            lambda:cat.activate(ops,"v1",0,now)]:
                try: attempt()
                except (PermissionError,ValueError): denied+=1
            assert denied==5
            hash3,passed=cat.stage(prod,"v2",good,20,now+500,now)
            assert passed
            cat.approve(review,"v2",hash3,now)
            cat.activate(ops,"v2",1,now)
            cat.activate(ops,"v1",2,now)  # rollback pointer, new audit generation
            current=cat.read(consumer,now)
            return {"first_quality_pass":pass1,"bad_quality_pass":pass2,"denied_attempts":denied,
                    "rollback_version":current[0],"generation":current[1],"published_rows":len(current[2]),
                    "audit":cat.db.execute("SELECT version,generation FROM audit ORDER BY generation").fetchall()}
        finally:
            cat.close()


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
