---
subject: di-effect:decision:lake-million-snapshots
role: decision
state: canonical
decision_id: DR-0069
decision_status: accepted
date: 2026-12-25
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0069: DuckLake Catalog Scale Measured at One Million Snapshots

## Context

DR-0068 measured the DuckLake catalog to 10,000 tables and 50,000 snapshots and left the
1,000,000-snapshot point extrapolated: at the 4.2 ms overall median about 70 minutes of commit
time and about 0.9 GB of catalog. DR-0060's measuring list names the snapshot-scale
measurement, and DR-0067 left prefix isolation, row and column grants and the remaining gates
open. On 2026-12-25 the owner asked to continue the DR-0060 gate measurement. This record
states what a local PostgreSQL catalog from DuckDB 2.0.1 shows at one million snapshots.

## Decision

**On loopback the catalog's commit latency still does not grow to 1,000,000 snapshots: the
window median stays at 4.1 to 5.7 ms, the catalog adds about 0.89 KB per snapshot and the data
directory 4 KiB per snapshot, a fresh attach stays at about 210 to 270 ms, and the full scan
and point read grow with snapshots.**

- **Whole run.** 1,000,000 commits of 50 rows each, one `bars` table partitioned by
  `trade_date`, took 5,818.9 s (about 97 minutes) in one process. The overall commit latency
  over the million commits was median 5.09 ms, p90 6.63 ms and max 1,051.98 ms. Host load was
  not controlled; a parallel build was running when the run started.
- **Commit latency windows.** The commit window medians were 4.1 ms at 100,000 snapshots
  (100,000 commits), 4.6 ms at 250,000 (150,000), 4.5 ms at 500,000 (250,000), 5.7 ms at
  750,000 (250,000) and 4.5 ms at 1,000,000 (250,000). The p90 values were 6.2, 8.5, 6.4, 6.6
  and 6.7 ms and the maxima 177.1, 394.4, 603.8, 207.1 and 1,052.0 ms.
- **Catalog growth.** The catalog was 96.6 MB at 100,000 snapshots, 228.4 MB at 250,000,
  448.1 MB at 500,000, 667.7 MB at 750,000 and 887.4 MB at 1,000,000: about 0.89 KB per
  snapshot. The catalog held 1,000,000 data files, one per commit, and 1,000,002 catalog
  snapshots including the table creation.
- **Data directory.** The data directory was 409.6 MB, 1.024 GB, 2.048 GB, 3.072 GB and
  4.096 GB at the five checkpoints: exactly 4 KiB per snapshot by disk-usage block count, one
  directory and one small Parquet file per commit rounded to a file-system block.
- **Fresh attach.** A fresh connection attached in 210.6, 222.7, 257.1, 268.0 and 212.9 ms at
  the five checkpoints; it did not grow with snapshot count.
- **Full scan.** A full scan took 4.271 s at 5,000,000 rows (100,000 snapshots), 10.403 s at
  12,500,000, 38.488 s at 25,000,000, 35.412 s at 37,500,000 and 48.914 s at 50,000,000 rows
  (1,000,000 snapshots). It grows with rows and files; the 500,000 point was slower than the
  750,000 point and is read as noise.
- **Point read.** A single `trade_date` filter at the midpoint took 0.079, 0.188, 0.567, 0.642
  and 0.925 s at the five checkpoints, each returning 50 rows, and grew with snapshot count.
- **Against DR-0068's extrapolation.** The catalog-size estimate held (about 0.9 GB). The
  commit-time estimate of about 70 minutes was low: the run took about 97 minutes at an overall
  median of 5.09 ms against DR-0068's 4.2 ms.

**What follows for the accepted direction.** One million snapshots stay within the measured
band for commit latency and catalog growth on one host with a local data path; the scan and
point-read cost at that scale are recorded for the read path, and no requirement changes.

## Alternatives Rejected

- **Leaving the million-snapshot point as extrapolation.** DR-0068 stated it as arithmetic
  from 50,000 snapshots; the measured point confirms the catalog growth and corrects the
  commit-time estimate upwards by about 27 minutes.
- **Reporting the window medians as a flat constant.** The 750,000 window was 5.7 ms against
  4.1 ms at 100,000 and 4.5 ms at 1,000,000; the record states the measured band and notes that
  host load was not controlled.
- **Reading the data directory figure as Parquet payload.** The 4 KiB per snapshot is the
  file-system block allocation for one directory and one small file per commit, not the Parquet
  byte size.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0061, DR-0065, DR-0067, DR-0068
and DR-0069, and the passage DR-0069 adds under Evidence and Revisit carries "(Added to by
DR-0069.)" with its link; the rest of DR-0060 stays in force. No requirement, package or
behaviour changes; the specifications keep DR-0060's direction.

Still unmeasured: object-storage prefix isolation and credentials on MinIO or S3; row, column
and purpose grants (O3); HA stream write rate; licence billing for a paid edition; cross-host
object-storage latency; and Arrow pull speed and type fidelity beyond DR-0060's loopback
figure.

## Evidence and Revisit

The repository owner asked on 2026-12-25 to continue the DR-0060 gate measurement, and the
Change `lake-million-snapshots` ran and records the measurement. Measured on one host on
2026-12-25 with DuckDB 2.0.1, its bundled `ducklake` extension `08089b16dc` and DuckLake format
version 1.1, against a throwaway local PostgreSQL 17.12 cluster over loopback with a local data
directory, one connection, `threads=1` and `memory_limit=1GB`. The script and raw results are in
the ignored local evidence directory `build/evidence/lake-million-snapshots/`: `million.py` and
`million_results.json`.

Revisit when a gate reports (object-storage prefix isolation, row and column grants, HA stream
write rate, paid licence billing, cross-host latency, Arrow fidelity); when a DuckLake release
changes the catalog schema or commit path; or when the owner answers O3.
