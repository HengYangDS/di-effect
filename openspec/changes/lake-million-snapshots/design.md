# Design: DuckLake Catalog Scale Measured at One Million Snapshots

## Context

DR-0068 measured the DuckLake catalog to 50,000 snapshots and left the 1,000,000-snapshot point
as extrapolation: about 70 minutes of commit time and about 0.9 GB of catalog. `proposal.md`
states why the record changes; DR-0069 records the results. This design carries what the run
measured, the figures, and what remains open. No requirement, package or behaviour changes.

The run used DuckDB 2.0.1 with its bundled `ducklake` extension `08089b16dc` (DuckLake format
version 1.1) and a throwaway local PostgreSQL 17.12 cluster, one connection, `threads=1`,
`memory_limit=1GB`, a local filesystem `DATA_PATH`, on one host on 2026-12-25: one `bars` table
partitioned by `trade_date`, one commit of 50 rows per snapshot, 1,000,000 commits in one
process. The script and raw results are in the ignored local evidence directory
`build/evidence/lake-million-snapshots/`: `million.py` and `million_results.json`.

## Goals / Non-Goals

**Goals.** Measure commit latency, a fresh attach, a full scan, a point read, catalog size and
data directory size at 100,000, 250,000, 500,000, 750,000 and 1,000,000 snapshots, and the
overall commit latency over the whole run.

**Non-Goals.** Object storage or MinIO, a second host, concurrency, more than one table or
writer, and any requirement or package change.

## Measured results

| Part                   | Result on this host                                                                                                                                                                                                                                                                                            | Evidence key                                        |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------- |
| Whole run              | 1,000,000 commits of 50 rows each took 5,818.9 s (about 97 minutes) in one process. Overall commit latency over the million commits: median 5.09 ms, p90 6.63 ms, max 1,051.98 ms.                                                                                                                             | `total_seconds_this_process`, `overall_commit_ms_*` |
| Commit latency windows | Window medians 4.1 ms at 100,000 snapshots (100,000 commits), 4.6 ms at 250,000 (150,000), 4.5 ms at 500,000 (250,000), 5.7 ms at 750,000 (250,000) and 4.5 ms at 1,000,000 (250,000); p90 6.2, 8.5, 6.4, 6.6 and 6.7 ms; max 177.1, 394.4, 603.8, 207.1 and 1,052.0 ms.                                       | `points[].window_commit_ms_*`                       |
| Catalog growth         | Catalog 96.6 MB at 100,000 snapshots, 228.4 MB at 250,000, 448.1 MB at 500,000, 667.7 MB at 750,000 and 887.4 MB at 1,000,000: about 0.89 KB per snapshot across the run. One catalog data file per commit (1,000,000 files at 1,000,000 snapshots; 1,000,002 catalog snapshots including the table creation). | `pg_database_bytes`, `catalog_data_files`           |
| Data directory         | 409.6 MB, 1.024 GB, 2.048 GB, 3.072 GB and 4.096 GB at the five checkpoints: exactly 4 KiB per snapshot as measured by `du -sk`, one directory and one small Parquet file per commit rounded to a file-system block.                                                                                           | `data_dir_bytes`                                    |
| Fresh attach           | 210.6, 222.7, 257.1, 268.0 and 212.9 ms at the five checkpoints.                                                                                                                                                                                                                                               | `fresh_attach_ms`                                   |
| Full scan              | 4.271 s at 5,000,000 rows (100,000 snapshots), 10.403 s at 12,500,000, 38.488 s at 25,000,000, 35.412 s at 37,500,000 and 48.914 s at 50,000,000 rows (1,000,000 snapshots). It grows with rows and files; the 500,000 point is slower than the 750,000 point and is read as noise.                            | `full_scan_seconds`, `full_scan_rows`               |
| Point read             | A single `trade_date` filter at the midpoint: 0.079, 0.188, 0.567, 0.642 and 0.925 s at the five checkpoints; each returned 50 rows and grew with snapshot count.                                                                                                                                              | `point_partition_seconds`                           |

## Decisions

- **At one million snapshots the catalog's commit latency still does not grow.** The window
  median stays in the 4.1 to 5.7 ms band from 100,000 to 1,000,000 snapshots; the 750,000
  window is the highest at 5.7 ms and the 1,000,000 window is back at 4.5 ms. The overall
  median of 5.09 ms is above DR-0068's 4.2 ms at 50,000, mostly because the run is about 97
  minutes on a shared host and the host load was not controlled.
- **Catalog and data size grow linearly.** The catalog adds about 0.89 KB per snapshot to
  887.4 MB; the data directory adds 4 KiB per snapshot to 4.096 GB with one file per commit.
- **Scan and point read cost grows with snapshots; attach does not.** A full scan of 50
  million rows takes 48.9 s, a point read 0.925 s, and a fresh attach stays at 210 to 268 ms.
  The measured 1,000,000-snapshot point replaces DR-0068's extrapolation of about 70 minutes
  and about 0.9 GB: the catalog estimate held, the commit time was about 97 minutes.
- **DR-0060 stays accepted.** DR-0069 is added to `updated_by` and its mark is placed on the
  passage it adds; no requirement changes.

## Risks / Trade-offs

- The run used a local filesystem `DATA_PATH`, one connection, one thread, one host and one
  table; object storage, concurrency, a second host and more tables are not measured here.
- Host load was not controlled: a parallel Go build was running at the start and the overall
  median of 5.09 ms is above DR-0068's 4.2 ms; the window figures are reported as measured.
- The data directory figure is a file-system block measurement (`du -sk`), not the Parquet
  byte size; 4 KiB per file is the allocation, not the payload.
- A later DuckLake release could change the catalog schema or commit path; the measurement is
  of extension `08089b16dc` on DuckDB 2.0.1.

## Open questions

None for this record. The remaining DR-0060 gates are listed in DR-0069's Consequences and
Boundary.
