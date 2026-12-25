---
subject: di-effect:decision:lake-prefix-isolation-gate
role: decision
state: canonical
decision_id: DR-0070
decision_status: accepted
date: 2026-12-25
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0070: The DuckLake Object-Storage Prefix Isolation Boundary Measured on MinIO

## Context

DR-0060 lists object-storage prefix isolation and credentials among the gates that bound the
accepted direction. DR-0067 measured the catalog authorization boundary on Postgres and stated
that prefix isolation belongs to the object-store identity policy, which its probe did not run.
On 2026-12-25 the owner asked to continue the DR-0060 gate measurement. This record states what
a MinIO user policy scoped to one bucket prefix permits and refuses for a DuckLake credential,
with two catalogs whose data paths are two prefixes of one bucket.

## Decision

**A MinIO user policy scoped to one bucket prefix confines a DuckLake credential's data-file
reads and writes to that prefix: its own prefix works, every data-file read or write under
another prefix is refused with HTTP 403, the Postgres catalog still attaches across prefixes,
and bucket listing is not needed.**

- **Setup.** MinIO DEVELOPMENT.2025-05-24 with mc DEVELOPMENT.2025-05-21 (the Bitnami legacy
  image in Docker; the Homebrew bottles segfault on this host and the official downloads are
  gone) on loopback, a throwaway PostgreSQL 17.12 catalog, and DuckDB 2.0.1 with its bundled
  `ducklake` extension, `threads=1`. Bucket `lake` holds prefixes `dbA/` and `dbB/`; catalog
  `lake_a` has `DATA_PATH` `s3://lake/dbA/` and catalog `lake_b` has `DATA_PATH`
  `s3://lake/dbB/`, each with one `bars` table of 5 rows.
- **Prefix-scoped read and write.** A user allowed GetObject, PutObject and DeleteObject on
  `lake/dbA/*` and ListBucket with prefix `dbA/*` attached `lake_a`, read it (`sum(k)` 10 over
  5 rows), inserted 3 rows and read the result (`sum(k)` 43 over 8 rows).
- **Cross-prefix refusal.** The same credential reading the `dbB` object directly, running a
  `sum(k)` query on `lake_b`, and inserting into `lake_b` each failed with HTTP 403 Forbidden on
  the GET or PUT of the `dbB` object.
- **The catalog is a separate boundary.** Attaching `lake_b` with the same credential succeeded
  because the catalog is in Postgres and is reached without the object store. A `count(*)` on
  `lake_b` returned 5, answered from the catalog statistics without reading the data file; the
  `sum(k)` that needs the file was refused.
- **Read-only credential.** A user allowed only GetObject on `lake/dbA/*` and ListBucket with
  prefix `dbA/*` attached and read `lake_a` (`sum(k)` 43 over 8 rows); its insert failed with
  HTTP 403 Forbidden on the PUT of the `dbA` object.
- **No bucket listing.** A user allowed GetObject, PutObject and DeleteObject on `lake/dbA/*`
  and no ListBucket attached `lake_a`, read it (`sum(k)` 43 over 8 rows) and inserted 3 rows:
  DuckLake reads file paths from the catalog, so listing is not needed to attach, read or
  write.
- **Catalog contents.** The Postgres catalogs store `data_path` `s3://lake/dbA/` and
  `s3://lake/dbB/` with relative file paths, one Parquet object per table under `main/bars/`.
  The catalog and its statistics are readable by whoever the Postgres role allows, independent
  of the object-store policy.

**What follows for the accepted direction.** Prefix isolation of DuckLake data files is enforced
by the object-store user policy on the data-path prefix, and the credential needs no bucket
listing. Because the catalog attaches across prefixes and answers counts from statistics without
touching data files, the storage policy and the catalog role must be applied together (DR-0067);
the storage policy stops data reads, not catalog metadata.

## Alternatives Rejected

- **Treating the catalog attach as proof of access.** Attaching another prefix's catalog
  succeeds with a credential that cannot read its data files, and `count(*)` is answered from
  catalog statistics; only a query that needs a column such as `sum(k)` (or a direct Parquet
  read) showed the HTTP 403.
- **Granting ListBucket to every reader.** A credential without ListBucket still attached, read
  and wrote through the paths the catalog holds; listing is a separate permission that the
  DuckLake path does not use.
- **Expecting DuckLake's read-only attach to replace a read-only policy.** A GetObject-only
  credential is refused on upload by the object store itself; the policy carries the read-only
  boundary for data files.
- **Using the Homebrew MinIO bottle or the official download.** The bottle segfaults on this
  host's CPU and the official download returns 410; the Bitnami legacy image is recorded as the
  source used, with the version consequence stated below.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0061, DR-0065, DR-0067, DR-0068,
DR-0069 and DR-0070, and the passage DR-0070 adds under Evidence and Revisit carries "(Added to
by DR-0070.)" with its link; the rest of DR-0060 stays in force. No requirement, package or
behaviour changes; the specifications keep DR-0060's direction.

Still unmeasured: row, column and purpose grants (O3); HA stream write rate; licence billing
for a paid edition; cross-host object-storage latency; and Arrow pull speed and type fidelity
beyond DR-0060's loopback figure.

## Evidence and Revisit

The repository owner asked on 2026-12-25 to continue the DR-0060 gate measurement, and the
Change `lake-prefix-isolation-gate` ran and records the measurement. Measured on one host on
2026-12-25 with DuckDB 2.0.1, a throwaway local PostgreSQL 17.12 catalog and a throwaway MinIO
DEVELOPMENT.2025-05-24 server (`bitnamilegacy/minio:latest`, MinIO DEVELOPMENT.2025-05-24,
mc DEVELOPMENT.2025-05-21) over loopback. The script and raw results are in the ignored local
evidence directory `build/evidence/lake-prefix-isolation/`: `probe.py` and
`probe_results.json`.

Revisit when a gate reports (row and column grants, HA stream write rate, paid licence billing,
cross-host latency, Arrow fidelity); when a MinIO or S3 release changes policy evaluation or
bucket listing; or when the owner answers O3.
