---
subject: di-effect:decision:lake-scale-gate
role: decision
state: canonical
decision_id: DR-0068
decision_status: accepted
date: 2026-12-25
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0068: DuckLake Catalog Scale Measured Beyond 5000 Tables and 10000 Snapshots

## Context

DR-0060 puts the snapshot-scale measurement on its measuring list and records that behaviour
beyond 5000 tables and 10000 snapshots is not yet measured; the fusion record design states T3
as about 288 thousand snapshots a day at 200 datasets per minute, one million in 3.5 days, and
old file versions. DR-0065 and DR-0067 recorded the other loopback gates and left this one
open. On 2026-12-25 the owner asked to continue the DR-0060 gate measurement. This record
states what a local PostgreSQL catalog from DuckDB 2.0.1 shows at 10,000 tables and 50,000
snapshots.

## Decision

**On loopback the catalog's commit latency does not grow to 10,000 tables and 50,000
snapshots: its median stays at 2.8 to 4.5 ms across table counts and 3.7 to 5.1 ms across
snapshot counts, the catalog size grows roughly linearly, and the full scan grows with the
rows and data files.**

- **Commit latency against table count.** One `CREATE TABLE` per commit took 12.3 s for 1,000
  tables, 88.6 s for 5,000 and 282.8 s for 10,000. A 15-commit `INSERT` window at each point
  had a median of 2.8 ms at 1,000 tables, 3.4 ms at 5,000 and 4.5 ms at 10,000 (p90 2.9, 3.9
  and 5.5 ms; the catalog was 12.6, 28.8 and 49.3 MB).
- **Commit latency against snapshot count.** 50,000 commits of 50 rows each, partitioned by
  `trade_date`, took 240.3 s in one process. Window medians were 4.8 ms at 2,000 snapshots,
  5.0 ms at 5,000, 4.4 ms at 10,000, 5.1 ms at 25,000 and 3.7 ms at 50,000; the overall median
  was 4.2 ms, p90 6.2 ms and max 762.6 ms.
- **Catalog growth.** The catalog was 10.3 MB at 2,000 snapshots, 13.0 MB at 5,000, 17.4 MB at
  10,000, 30.6 MB at 25,000 and 52.7 MB at 50,000, with one catalog data file per commit
  (50,000 at 50,000 snapshots). That is about 0.88 KB per snapshot between 2,000 and 50,000.
- **Reads.** A fresh attach took 233, 216, 224, 281 and 230 ms at the five checkpoints, with no
  growth. A full scan took 0.117 s at 100,000 rows (2,000 snapshots), 0.373 s at 500,000 rows
  (10,000), 1.080 s at 1,250,000 rows (25,000) and 2.609 s at 2,500,000 rows (50,000). A point
  read with one `trade_date` filter took 0.06 to 1.45 s across the checkpoints, noisy and not
  monotonic.
- **Extrapolation.** At the measured 4.2 ms median, 288,000 snapshots a day is about 20
  minutes of single-threaded commit time and one million snapshots about 70 minutes; at about
  0.88 KB per snapshot the catalog would be about 0.9 GB at one million. These are arithmetic
  over the measured figures, not measurements.

**What follows for the accepted direction.** The scale gate shows no growth in commit latency
to 10,000 tables and 50,000 snapshots on a local filesystem data path with one connection; the
T3 arithmetic holds on the measured median, and nothing here triggers a second horizon or a
catalog split. The million-snapshot point, object storage, concurrency and a second host
remain unmeasured; DR-0060's ruling stays in force and no requirement changes.

## Alternatives Rejected

- **Treating the extrapolation as a measurement of one million snapshots.** 50,000 commits
  ran; the million point was not run and is stated only as arithmetic.
- **Reading the flat commit median as a capacity limit.** The run used one connection, one
  thread, a local filesystem data path and one host; it shows mechanism and order of magnitude
  on loopback, not a production ceiling.
- **Reading the point-read figures as a trend.** The point-read times move between 0.06 and
  1.45 s without order; they are reported as measured.
- **Taking the scale gate as closure of T3.** T3's old file versions and the million-snapshot
  point are extrapolated or open, and the second-catalog split decision is left to a later
  measurement.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0061, DR-0065, DR-0067 and
DR-0068, and the passage DR-0068 adds under Evidence and Revisit carries "(Added to by
DR-0068.)" with its link; the rest of DR-0060 stays in force. No requirement, package or
behaviour changes; the specifications keep DR-0060's direction.

Still unmeasured: the 1,000,000-snapshot point; object-storage prefix isolation and credentials
on MinIO or S3; row, column and purpose grants (O3); HA stream write rate; licence billing for
a paid edition; cross-host object-storage latency; and Arrow pull speed and type fidelity
beyond DR-0060's loopback figure.

## Evidence and Revisit

The repository owner asked on 2026-12-25 to continue the DR-0060 gate measurement, and the
Change `lake-scale-gate` ran and records the gate. Measured on one host on 2026-12-25 with
DuckDB 2.0.1, its bundled `ducklake` extension `08089b16dc` and DuckLake format version 1.1,
against a throwaway local PostgreSQL 17.12 cluster over loopback, one connection, `threads=1`,
`memory_limit=1GB` and a local filesystem data path. The script and raw results are in the
ignored local evidence directory `build/evidence/lake-scale-gate/`: `scale.py` and
`scale_results.json`.

Revisit when a gate reports (the million-snapshot point, object-storage prefix isolation, row
and column grants, HA stream write rate, paid licence billing, cross-host latency, Arrow
fidelity); when a DuckLake release changes the catalog layout or scan cost; or when the
snapshot count approaches the million-snapshot scale.
