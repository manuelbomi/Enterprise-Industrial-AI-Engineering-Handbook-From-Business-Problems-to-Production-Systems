"""A durable, signed release-pointer lab. Not a substitute for enterprise IAM.

The signing authority and approval authority use separate Ed25519 keys.
The local SQLite file is assumed to be protected from direct writes; a real
system additionally requires authenticated service identities, external audit
storage, revocation distribution, backup encryption and trusted time.
"""
from contextlib import closing
import hashlib
import json
import sqlite3
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def signed_release(key, *, scope, version, contract, artifact, expires, evidence):
    """Sign the exact artifact and evaluation evidence; never ship the private key."""
    manifest = canonical(dict(scope=scope, version=version, contract=contract,
                              artifact_sha256=digest(artifact), expires=expires,
                              evidence_sha256=digest(evidence)))
    return manifest, key.sign(manifest)


def approval(key, manifest, generation, action):
    """Bind authorization to this exact release, generation and operation."""
    payload = canonical(dict(manifest_sha256=digest(manifest), generation=generation, action=action))
    return key.sign(payload)


class Registry:
    def __init__(self, path, release_key, approver_key):
        self.path, self.release_key, self.approver_key = path, release_key, approver_key
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
        if release_key.public_bytes(Encoding.Raw, PublicFormat.Raw) == approver_key.public_bytes(Encoding.Raw, PublicFormat.Raw):
            raise ValueError("separate trust roots required")
        with closing(self.connect()) as db, db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS releases(
              scope TEXT, version INTEGER, manifest BLOB NOT NULL, signature BLOB NOT NULL,
              artifact BLOB NOT NULL, evidence BLOB NOT NULL, revoked INTEGER DEFAULT 0,
              PRIMARY KEY(scope,version));
            CREATE TABLE IF NOT EXISTS active(scope TEXT PRIMARY KEY, version INTEGER, generation INTEGER);
            CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, scope TEXT, version INTEGER,
              generation INTEGER, action TEXT, event_time INTEGER);
            """)

    def connect(self):
        return sqlite3.connect(self.path, timeout=5)

    def verify(self, manifest, signature, artifact, evidence):
        if len(manifest) > 8192 or not 0 < len(artifact) <= 1_000_000 or not 0 < len(evidence) <= 1_000_000:
            raise ValueError("size limit")
        self.release_key.verify(signature, manifest)
        m = json.loads(manifest)
        if (set(m) != {"scope","version","contract","artifact_sha256","expires","evidence_sha256"}
                or canonical(m) != manifest or not isinstance(m["scope"],str) or not m["scope"]
                or not isinstance(m["contract"],str) or not m["contract"]
                or type(m["version"]) is not int or m["version"] < 1
                or type(m["expires"]) is not int or m["artifact_sha256"] != digest(artifact)
                or m["evidence_sha256"] != digest(evidence)):
            raise ValueError("manifest mismatch")
        return m

    def register(self, manifest, signature, artifact, evidence):
        m = self.verify(manifest, signature, artifact, evidence)
        # INSERT (not REPLACE): a version is immutable, even if the signer retries.
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO releases(scope,version,manifest,signature,artifact,evidence) VALUES(?,?,?,?,?,?)",
                       (m["scope"],m["version"],manifest,signature,artifact,evidence))

    def activate(self, scope, version, contract, generation, authorization, now, action="promote"):
        if action not in ("promote","rollback"):
            raise ValueError("invalid action")
        with closing(self.connect()) as db, db:
            # Serialize writers so concurrent promotions cannot silently overwrite.
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT manifest,signature,artifact,evidence,revoked FROM releases WHERE scope=? AND version=?",
                             (scope,version)).fetchone()
            if row is None or row[-1]:
                raise ValueError("missing or revoked release")
            m = self.verify(*row[:4])
            if m["scope"] != scope or m["version"] != version or m["contract"] != contract or now >= m["expires"]:
                raise ValueError("invalid scope, contract or expiry")
            previous = db.execute("SELECT version,generation FROM active WHERE scope=?", (scope,)).fetchone()
            actual = previous[1] if previous else 0
            if generation != actual:
                raise ValueError("stale generation")
            if action == "rollback" and (not previous or version >= previous[0]):
                raise ValueError("rollback must select an older release")
            if action == "promote":
                # History, not merely current pointer, prevents replay after rollback.
                high = db.execute("SELECT MAX(version) FROM audit WHERE scope=? AND action='promote'", (scope,)).fetchone()[0]
                if high is not None and version <= high:
                    raise ValueError("promotion must advance version")
            self.approver_key.verify(authorization, canonical(dict(manifest_sha256=digest(row[0]),
                                                                  generation=generation,action=action)))
            db.execute("INSERT INTO active VALUES(?,?,?) ON CONFLICT(scope) DO UPDATE SET version=excluded.version,generation=excluded.generation",
                       (scope,version,actual+1))
            db.execute("INSERT INTO audit(scope,version,generation,action,event_time) VALUES(?,?,?,?,?)",
                       (scope,version,actual+1,action,now))
            return actual+1

    def resolve(self, scope, contract, now):
        """Every read re-verifies the pinned trust root, contract, expiry/revocation."""
        with closing(self.connect()) as db:
            row = db.execute("""SELECT r.manifest,r.signature,r.artifact,r.evidence,r.revoked,a.generation,a.version
                FROM active a JOIN releases r ON a.scope=r.scope AND a.version=r.version WHERE a.scope=?""",
                             (scope,)).fetchone()
        if not row or row[4]:
            raise ValueError("abstain: no non-revoked active release")
        m = self.verify(*row[:4])
        if m["scope"] != scope or m["version"] != row[6] or m["contract"] != contract or now >= m["expires"]:
            raise ValueError("abstain: contract or expiry")
        return row[2], row[5]

    def revoke(self, scope, version, now, authorization):
        # A distinct signed operation, not an unauthenticated database update.
        payload = canonical(dict(scope=scope,version=version,action="revoke"))
        self.approver_key.verify(authorization,payload)
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("UPDATE releases SET revoked=1 WHERE scope=? AND version=? AND revoked=0",
                          (scope,version)).rowcount != 1:
                raise ValueError("no unrevoked release")
            db.execute("INSERT INTO audit(scope,version,generation,action,event_time) VALUES(?,?,NULL,?,?)",
                       (scope,version,"revoke",now))

    def backup(self, destination):
        # SQLite online backup produces a consistent copy, even with a WAL.
        with closing(self.connect()) as source, closing(sqlite3.connect(destination)) as target:
            source.backup(target)
