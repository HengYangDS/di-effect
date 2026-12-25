# Design: DuckLake Object-Storage Prefix Isolation Measured on MinIO

## Context

DR-0060 names object-storage prefix isolation and credentials among the gates; DR-0067 measured
the catalog authorization boundary on Postgres and left prefix isolation to the object-store
identity policy. `proposal.md` states why the record changes; DR-0070 records the results.
This design carries what the run measured and what stays open. No requirement, package or
behaviour changes.

The run used DuckDB 2.0.1 with its bundled `ducklake` extension `08089b16dc` on one host on
2026-12-25, against a throwaway local PostgreSQL 17.12 catalog and a throwaway MinIO server in
Docker (`bitnamilegacy/minio:latest`: MinIO DEVELOPMENT.2025-05-24, mc DEVELOPMENT.2025-05-21).
The Homebrew `minio` and `minio-mc` bottles segfault on this host's CPU, dl.min.io returned 410,
and Docker Hub and quay.io have no MinIO image; the Bitnami legacy image was the source used.

The probe created bucket `lake` with two prefixes, `dbA/` and `dbB/`, and two DuckLake catalogs:
`lake_a` with `DATA_PATH` `s3://lake/dbA/` and `lake_b` with `DATA_PATH` `s3://lake/dbB/`, each
with one `bars` table (5 rows). MinIO users carried static policies:
`userA` allows GetObject, PutObject and DeleteObject on `lake/dbA/*` and ListBucket with prefix
`dbA/*`; `userAro` allows GetObject on `lake/dbA/*` and ListBucket with prefix `dbA/*`;
`userAnolist` allows GetObject, PutObject and DeleteObject on `lake/dbA/*` and no ListBucket.
The script and raw results are in `build/evidence/lake-prefix-isolation/`: `probe.py` and
`probe_results.json`.

## Goals / Non-Goals

**Goals.** Measure whether a MinIO user policy scoped to one prefix confines a DuckLake
credential's data-file reads and writes to that prefix, what a read-only credential permits and
refuses, whether bucket listing is needed, and what the catalog still shows across prefixes.

**Non-Goals.** Short-lived credentials or STS, bucket policies, anonymous access, row, column
and purpose grants (O3), multiple writers, concurrency, a second host, and any requirement or
package change.

## Measured results

| Part                         | Result on this host                                                                                                                                                                                                                                                            | Evidence key                                                             |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------ |
| Prefix-scoped read/write     | With the policy on `lake/dbA/*`, DuckDB attached `lake_a` and read it (`sum(k)` 10 over 5 rows), inserted 3 rows and read the result (`sum(k)` 43 over 8 rows).                                                                                                                | `userA_rw.attach_a`, `read_a_sum`, `insert_a`, `read_a_after_insert_sum` |
| Cross-prefix refusal         | The same credential reading the `dbB` object directly, running a `sum(k)` query on `lake_b`, and inserting into `lake_b` each failed with HTTP 403 Forbidden on GET or PUT.                                                                                                    | `userA_rw.read_parquet_b_direct`, `read_b_sum`, `insert_b`               |
| Catalog attach across prefix | Attaching `lake_b` with the same credential succeeded: the catalog is in Postgres and is reached without the object store. A `count(*)` on `lake_b` returned 5, answered from the catalog statistics without reading the data file.                                            | `userA_rw.attach_b`, `count_b_from_catalog_stats`                        |
| Read-only credential         | `userAro` attached and read `lake_a` (`sum(k)` 43 over 8 rows) and its insert failed with HTTP 403 Forbidden on PUT.                                                                                                                                                           | `userAro.read_a_sum`, `insert_a`                                         |
| No bucket listing            | `userAnolist`, without ListBucket, attached `lake_a`, read it (`sum(k)` 43 over 8 rows) and inserted 3 rows: file paths come from the catalog, so listing is not needed.                                                                                                       | `userAnolist.attach_a`, `read_a_sum`, `insert_a`                         |
| Catalog contents             | The Postgres catalogs store `data_path` `s3://lake/dbA/` and `s3://lake/dbB/` and relative file paths (`path_is_relative` true); one object per table under `main/bars/`. The catalog is readable by whoever the Postgres role allows, independent of the object-store policy. | `catalog`, `objects_a`, `objects_b`                                      |

## Decisions

- **The object-store user policy is the prefix boundary.** A credential allowed only on one
  prefix reads and writes its own DuckLake table and is refused with HTTP 403 on every data-file
  read or write under another prefix, both through DuckLake and by direct Parquet read.
- **The catalog is a separate boundary.** Attaching another catalog succeeds regardless of the
  storage policy, and a count answered from catalog statistics returns without touching the data
  files; the storage policy stops schema and file reads (a column query), not metadata.
- **Bucket listing is not needed for DuckLake.** A credential without ListBucket attaches, reads
  and writes through the paths the catalog holds; listing is a separate permission.
- **Read-only is a policy, not a DuckLake option.** A GetObject-only credential reads and is
  refused on upload; DuckLake's own read-only attach was measured in DR-0067.
- **DR-0060 stays accepted.** DR-0070 is added to `updated_by` and its mark is placed on the
  passage it adds; no requirement changes.

## Risks / Trade-offs

- The probe's catalog connections used the Postgres superuser, so the catalog role and the
  storage policy were not combined in one credential; DR-0067 measured the catalog roles alone
  and the two must be applied together.
- The policies were MinIO user policies attached to static access keys; bucket policies,
  STS, short-lived credentials and per-table policies were not tested.
- The MinIO server was the Bitnami legacy image (MinIO DEVELOPMENT.2025-05-24), not the current
  release, because the Homebrew bottle segfaults on this host and the official downloads are
  gone; a newer MinIO could differ.
- One host, one connection, loopback, one table per prefix.

## Open questions

None for this record. Row, column and purpose grants stay O3, the owner's.
