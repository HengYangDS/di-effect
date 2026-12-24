# Design: DuckLake Catalog Scale Measured Beyond 5000 Tables and 10000 Snapshots

## Context

DR-0060 lists the snapshot-scale measurement on its measuring list and records that behaviour
beyond 5000 tables and 10000 snapshots is not yet measured; the fusion record design states T3
as 288 thousand snapshots a day at 200 datasets per minute, one million in 3.5 days, and old
file versions. `proposal.md` states why the record changes; DR-0068 records the results. This
design carries what the run measured, the figures, and what remains extrapolated or open. No
requirement, package or behaviour changes.

The run used DuckDB 2.0.1 with its bundled `ducklake` extension `08089b16dc` (DuckLake format
version 1.1) and a throwaway local PostgreSQL 17.12 cluster, one connection, `threads=1`,
`memory_limit=1GB`, a local filesystem `DATA_PATH`, on one host on 2026-12-25. The script and
raw results are in the ignored local evidence directory `build/evidence/lake-scale-gate/`:
`scale.py` and `scale_results.json`.

## Goals / Non-Goals

**Goals.** Measure commit latency against table count up to 10,000 tables and against snapshot
count up to 50,000 snapshots; record catalog size, a fresh attach, a full scan and a point
read at each snapshot checkpoint.

**Non-Goals.** The 1,000,000-snapshot point (extrapolated only), object storage or MinIO, a
second host, concurrency, and any requirement or package change.

## Measured results

| Part                                  | Result on this host                                                                                                                                                                                                                                                                                         | Evidence key                                   |
| ------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| Commit latency against table count    | One `CREATE TABLE` per commit: 1,000 tables in 12.3 s, 5,000 in 88.6 s, 10,000 in 282.8 s. A 15-commit `INSERT` window at each point: median 2.8 ms at 1,000 tables, 3.4 ms at 5,000 and 4.5 ms at 10,000 (p90 2.9, 3.9 and 5.5 ms). Catalog size 12.6 MB, 28.8 MB and 49.3 MB.                             | `tables`                                       |
| Commit latency against snapshot count | 50,000 commits of 50 rows each, partitioned by `trade_date`, took 240.3 s in one process. Window medians: 4.8 ms at 2,000 snapshots, 5.0 ms at 5,000, 4.4 ms at 10,000, 5.1 ms at 25,000 and 3.7 ms at 50,000; overall median 4.2 ms, p90 6.2 ms, max 762.6 ms.                                             | `snapshots.points`, `overall_commit_ms_median` |
| Catalog growth                        | Catalog size 10.3 MB at 2,000 snapshots, 13.0 MB at 5,000, 17.4 MB at 10,000, 30.6 MB at 25,000 and 52.7 MB at 50,000; one catalog data file per commit (50,000 at 50,000 snapshots).                                                                                                                       | `pg_database_bytes`, `catalog_data_files`      |
| Fresh attach                          | 233, 216, 224, 281 and 230 ms at the five checkpoints; no growth with snapshot count.                                                                                                                                                                                                                       | `fresh_attach_ms`                              |
| Full scan                             | 0.117 s at 100,000 rows (2,000 snapshots), 0.373 s at 500,000 rows (10,000), 1.080 s at 1,250,000 rows (25,000) and 2.609 s at 2,500,000 rows (50,000); it grows with the row count and file count.                                                                                                         | `full_scan_seconds`, `full_scan_rows`          |
| Point read                            | A single `trade_date` filter at the midpoint: 0.06 to 1.45 s over the checkpoints, noisy and not monotonic.                                                                                                                                                                                                 | `point_partition_seconds`                      |
| Extrapolation                         | At the 4.2 ms overall median, 288,000 snapshots a day is about 20 minutes of single-threaded commit time, and one million snapshots about 70 minutes; the catalog grows by about 0.88 KB per snapshot between 2,000 and 50,000, so one million is about 0.9 GB. These are extrapolations, not measurements. | derived from `snapshots`                       |

## Decisions

- **The scale gate is measured to 10,000 tables and 50,000 snapshots; commit latency does not
  grow.** The median stays in the 2.8 to 4.5 ms band across table counts and the 3.7 to 5.1 ms
  band across snapshot counts, and the catalog size grows roughly linearly with both.
- **The 1,000,000-snapshot point stays extrapolated.** 50,000 commits ran in about four
  minutes; the million point was not run and is stated only as arithmetic from the measured
  median and growth.
- **The scan cost is rows and files, not snapshot count.** Full scans take 0.117 s at 100,000
  rows and 2.609 s at 2,500,000 rows with one data file per commit; a point read stays below
  1.5 s throughout.
- **DR-0060 stays accepted.** DR-0068 is added to `updated_by` and its mark is placed on the
  passage it adds; no requirement changes.

## Risks / Trade-offs

- The run used a local filesystem `DATA_PATH` and one connection, single-threaded; object
  storage, concurrency and a second host are not measured here.
- The point-read figures are noisy across checkpoints and are reported as measured, not
  interpreted.
- A later DuckLake release could change the catalog growth or scan cost; the measurement is of
  extension `08089b16dc` on DuckDB 2.0.1.

## Open questions

- Whether a million-snapshot catalog needs the second horizon or a second catalog split at
  that scale is left to a later measurement; nothing here triggers a split.
