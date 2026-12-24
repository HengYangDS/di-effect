---
subject: di-effect:decision:lake-catalog-authorization-gate
role: decision
state: canonical
decision_id: DR-0067
decision_status: accepted
date: 2026-12-24
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0067: The DuckLake Catalog Authorization Boundary Measured on Postgres

## Context

DR-0060 lists the catalog authorization boundary among the gates that bound the accepted
direction, and DR-0065 recorded the loopback gates while leaving this one unmeasured. The
fusion record design states the boundary as the reader role, prefix isolation, inlining, row
and column statistics readable from the catalog, and the `skip_stats_columns` version and full
suppression; it noted that the earlier measurement used a DuckDB file catalog and left the
Postgres reader role untested. On 2026-12-24 the owner asked to continue the DR-0060 gate
measurement. This record states what a PostgreSQL 17.12 catalog from DuckDB 2.0.1 shows for
the reader role, statistics, inlining and data path, and what remains open.

## Decision

**On a Postgres catalog a reader role reads metadata and data but writes nothing, the catalog
itself exposes column statistics and inlined rows, `skip_stats_columns` suppresses bounds per
table only with named columns and no wildcard, and prefix isolation is not a catalog property.**

- **Reader role.** A Postgres role with USAGE on the schema and SELECT on the catalog tables
  attached the catalog, read the table's 15 rows and attached in READ_ONLY mode. Its INSERT,
  DELETE, UPDATE and CREATE TABLE on a plain attach failed at commit, the READ_ONLY attach
  refused the write before commit, and `set_option` failed with "permission denied for table
  ducklake_metadata". A table created after the first grant had its own
  `ducklake_inlined_data_2_2` table that the reader could not read ("permission denied for
  table ducklake_inlined_data_2_2") until the grant was renewed; it then read 5 rows. Grants
  must therefore cover catalog tables created later.
- **Statistics readable from the catalog.** The reader read `ducklake_file_column_stats` and
  `ducklake_table_column_stats` with plain SELECT: per-file `min_value`, `max_value` and
  `value_count`, and per-table bounds. One file recorded `price` 0.0 to 13.5 over 10 rows and
  `symbol` 0 to 9; the next file recorded `symbol` 10 to 14 and no `price` bounds.
- **Inlining.** With `DATA_INLINING_ROW_LIMIT` 100, row values of a five-row table were stored
  in the catalog table `ducklake_inlined_data_2_2` and a role with SELECT read them. Inlining
  off (limit 0) left no such table. Inlining on therefore places row data inside the catalog
  metadata domain every catalog reader can select.
- **`skip_stats_columns`.** The option is set per table, takes a column name or a list of
  column names and is stored in `ducklake_metadata` as comma-separated column ids (for example
  `1,2`) with table scope. A wildcard `*` is refused with a binder error. The option applies to
  files written after it is set: the earlier file kept `price` 0.0 to 13.5 with count 10, and
  the later file had NULL bounds with `value_count` 5. Listing every column of a three-column
  table (stored as `1,2,3`) produced file statistics rows with `value_count` 3 and NULL bounds
  and table statistics with NULL bounds; counts remain recorded. Full suppression is therefore
  listing every column, and a column added later is not covered. The probe ran DuckDB 2.0.1
  with the bundled `ducklake` extension `08089b16dc` and DuckLake format version 1.1.
- **Data path and prefix.** The catalog stores one absolute `data_path` in its metadata and
  relative file paths (`path_is_relative` true). Attaching with a different `DATA_PATH` was
  refused because it did not match the catalog's path, and with `OVERRIDE_DATA_PATH` true the
  reader attached and read the same 15 rows. The catalog does not confine paths to a prefix;
  prefix isolation belongs to the object-store identity policy, which this probe did not run.

**What follows for the accepted direction.** The fusion record design's conditions for a
DuckLake route — inlining off, statistics limited or `skip_stats_columns` verified, a reader
role that selects metadata only — hold on the Postgres catalog with three qualifications:
inlining must stay off, full suppression means listing every column before the writes it is to
cover, and catalog grants must be renewed or given by default privileges for tables created
later. Prefix isolation and the object-storage side stay with the bucket policy; row and column
grants and the controlled writer are DR-0066's and the owner's open question O3. DR-0060's
ruling stays in force and no requirement changes.

## Alternatives Rejected

- **Treating the catalog reader role as the whole authorization boundary.** The role stops
  writes to the catalog and data, but it reads all statistics and any inlined rows, and it can
  attach with `OVERRIDE_DATA_PATH`; the boundary also needs inlining off, statistics
  suppression and the object-store prefix policy.
- **Setting a wildcard or reading the option as global.** `skip_stats_columns` is per table,
  a wildcard is refused, and a call without a table is refused; the stored value is a list of
  column ids, so a column added later is not suppressed.
- **Relying on the statistics being absent after the option is set.** Files written before the
  option keep their recorded bounds, and value counts remain recorded for suppressed columns.
- **Treating the local filesystem probe as object-storage prefix isolation.** No object store,
  bucket policy or short-lived credential ran in this probe; the data path was a local
  directory.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0061, DR-0065 and DR-0067, and the
passage DR-0067 adds under Evidence and Revisit carries "(Added to by DR-0067.)" with its link;
the rest of DR-0060 stays in force. No requirement, package or behaviour changes; the
specifications keep DR-0060's direction.

Still unmeasured: object-storage prefix isolation and credentials on MinIO or S3; row, column
and purpose grants (O3); HA stream write rate; licence billing for a paid edition; cross-host
object-storage latency; Arrow pull speed and type fidelity beyond DR-0060's loopback figure;
and scale beyond 5000 tables and 10000 snapshots.

## Evidence and Revisit

The repository owner asked on 2026-12-24 to continue the DR-0060 gate measurement, and the
Change `lake-catalog-authorization-gate` ran and records the boundary. Measured on one host on
2026-12-24 with DuckDB 2.0.1, its bundled `ducklake` extension `08089b16dc` and DuckLake format
version 1.1, against a throwaway local PostgreSQL 17.12 cluster over loopback with a local
data directory. The script and raw results are in the ignored local evidence directory
`build/evidence/lake-catalog-authorization-gate/`: `probe.py` and `probe_results.json`.

Revisit when a gate reports (object-storage prefix isolation, row and column grants, HA stream
write rate, paid licence billing, cross-host latency, Arrow fidelity, snapshot scale); when a
DuckLake release changes `skip_stats_columns`, the catalog schema or default grants; or when
the owner answers O3.
