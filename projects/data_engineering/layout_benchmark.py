"""Measure actual Parquet layouts with Arrow metadata and DuckDB query parity."""
from __future__ import annotations

import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter


def run(root: Path, days=24, per_day=5000, seed=172):
    import duckdb
    import numpy as np
    import pyarrow as pa
    import pyarrow.dataset as ds
    import pyarrow.parquet as pq

    if days<4 or per_day<100:
        raise ValueError("need at least four dates and 100 rows per date")
    rng=np.random.default_rng(seed)
    n=days*per_day
    day=np.repeat(np.arange(days,dtype=np.int32),per_day)
    # Deliberate skew: one line supplies 80% of the readings.
    hot=rng.random(n)<.8
    asset=np.where(hot,0,rng.integers(1,40,size=n))
    pressure=rng.normal(130,5,n)
    table=pa.table({"day":day,"asset":asset,"pressure":pressure,"sequence":np.arange(n)})
    # Baseline is deliberately shuffled; partitioned layout clusters by day.
    shuffled=table.take(pa.array(rng.permutation(n)))
    unpartitioned=root/"unpartitioned.parquet"
    pq.write_table(shuffled,unpartitioned,compression="zstd",row_group_size=5000)
    partitioned=root/"partitioned"
    ds.write_dataset(table,partitioned,format="parquet",
                     partitioning=ds.partitioning(pa.schema([("day",pa.int32())]),flavor="hive"),
                     max_rows_per_group=5000,max_rows_per_file=10000)
    d_single=ds.dataset(unpartitioned,format="parquet")
    d_parts=ds.dataset(partitioned,format="parquet",partitioning="hive")
    target=days//2
    expression=ds.field("day")==target
    metrics={}
    conn=duckdb.connect(config={"threads":2})
    try:
        for name,dataset,path in [("unpartitioned",d_single,unpartitioned),
                                  ("partitioned",d_parts,partitioned)]:
            candidates=list(dataset.get_fragments(filter=expression))
            files=[Path(f.path) for f in candidates]
            # Candidate compressed file bytes, NOT OS disk I/O or bytes actually scanned.
            bytes_candidate=sum(p.stat().st_size for p in files)
            all_files=[Path(f.path) for f in dataset.get_fragments()]
            grouping=0
            for fragment in candidates:
                grouping+=len(fragment.split_by_row_group(filter=expression)) if name=="unpartitioned" else fragment.metadata.num_row_groups
            query_path=str(path if path.is_file() else path/"**/*.parquet")
            samples=[]
            observed=None
            for _ in range(5):
                start=perf_counter()
                result=conn.execute("""SELECT COUNT(*), AVG(pressure) FROM read_parquet(?,hive_partitioning=?)
                    WHERE day=?""",(query_path,name=="partitioned",target)).fetchall()[0]
                samples.append(perf_counter()-start)
                observed=result
            assert observed[0]==per_day
            assert abs(observed[1]-float(pressure[day==target].mean()))<1e-9
            metrics[name]={"files_total":len(all_files),"candidate_files":len(files),
                           "candidate_file_bytes":bytes_candidate,"candidate_row_groups":grouping,
                           "all_compressed_file_bytes":sum(p.stat().st_size for p in all_files),
                           "count":observed[0],"mean_pressure":observed[1],
                           "warm_median_seconds":median(samples[1:]),"run_seconds":samples}
        return {"seed":seed,"days":days,"rows":n,"target_day":target,
                "hot_asset_fraction":float(hot.mean()),"results":metrics}
    finally:
        conn.close()


if __name__=="__main__":
    with TemporaryDirectory(prefix="handbook-layout-") as folder:
        print(json.dumps(run(Path(folder)),indent=2))
