"""Actual SQLite backup, digest check, recovery into a separate directory, replay."""
from __future__ import annotations

from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from time import perf_counter

from projects.data_engineering.cdc import Mirror,changes


def digest(path):
    h=hashlib.sha256()
    with open(path,"rb") as handle:
        for block in iter(lambda:handle.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()


def backup(source, destination):
    # Copying a live .sqlite file alone can omit WAL commits. SQLite online
    # backup gives a consistent database, including committed changes.
    with closing(sqlite3.connect(destination)) as target:
        source.backup(target)
        if target.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
            raise ValueError("backup failed SQLite integrity check")
    return digest(destination)


def restore(snapshot, expected_digest, target):
    import shutil
    if digest(snapshot)!=expected_digest:
        raise ValueError("snapshot integrity mismatch")
    # New isolated restoration, not overwriting active data or deleting evidence.
    if target.exists():
        raise FileExistsError(target)
    with open(snapshot,"rb") as src, open(target,"xb") as dst:
        shutil.copyfileobj(src,dst)
    if digest(target)!=expected_digest:
        raise ValueError("restored copy differs")
    mirror=Mirror(target)
    if mirror.db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
        mirror.close()
        raise ValueError("restored DB integrity check failed")
    return mirror


def run():
    with TemporaryDirectory(prefix="handbook-recovery-") as folder:
        root=Path(folder)
        source=Mirror(root/"active.sqlite")
        log=changes()
        try:
            for event in log[:4]:
                source.apply(event)
            snap=root/"checkpoint.sqlite"
            checksum=backup(source.db,snap)
            checkpoint_offsets={p:source.next_offset(p) for p in ("A","B")}
            for event in log[4:]:
                source.apply(event)
            expected=source.all_rows()
            start=perf_counter()
            recovered=restore(snap,checksum,root/"restored.sqlite")
            try:
                before_replay=recovered.all_rows()
                # Replay the durable source by per-partition checkpoint, not just
                # its most recent N wall-clock minutes. Source retention is vital.
                replay=[c for c in log if c.offset>=checkpoint_offsets[c.partition]]
                for event in replay:
                    recovered.apply(event)
                final=recovered.all_rows()
                elapsed=perf_counter()-start
                assert final==expected
            finally:
                recovered.close()
            broken=root/"corrupt.sqlite"
            data=snap.read_bytes()
            broken.write_bytes(data[:-1]+bytes([data[-1]^1]))
            try: restore(broken,checksum,root/"must-not-create.sqlite")
            except ValueError: detected=True
            else: raise AssertionError("corruption not detected")
            return {"snapshot_bytes":snap.stat().st_size,"checkpoint_offsets":checkpoint_offsets,
                    "source_records_after_snapshot":len(replay),"rows_before_replay":before_replay,
                    "rows_after_replay":final,"matches_active":final==expected,
                    "corrupt_snapshot_rejected":detected,"observed_restore_replay_seconds":elapsed}
        finally:
            source.close()


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
