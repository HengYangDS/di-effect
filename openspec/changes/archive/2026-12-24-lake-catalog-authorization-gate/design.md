# Design: DuckLake Catalog Authorization Boundary Measured on Postgres

## Context

DR-0060 lists the catalog authorization boundary among the gates that bound the accepted
direction, and DR-0065 left it unmeasured. The fusion record design states T5' as "reader role,
prefix isolation, inlining row and column statistics readable from the catalog,
`skip_stats_columns` version and full suppression" and noted that the earlier measurement used
a DuckDB file catalog with the Postgres reader role untested. `proposal.md` states why the
record changes; DR-0067 records the results. This design carries what the probe tested, the
figures, the conditions they hold under and what remains open. No requirement, package or
behaviour changes.

The probe ran on 2026-12-24 on one host: DuckDB 2.0.1 with its bundled `ducklake` extension
`08089b16dc` (DuckLake format version 1.1, `created_by` "DuckDB 8d78114e90"), and PostgreSQL
17.12 started as a throwaway local cluster with trust authentication on loopback. Data files
were written to a local directory. The script and raw results are in the ignored local evidence
directory `build/evidence/lake-catalog-authorization-gate/`: `probe.py` and
`probe_results.json`.

## Goals / Non-Goals

**Goals.** Measure on a Postgres catalog what a reader role can read and write; what the
catalog exposes as statistics and inlined rows; which `skip_stats_columns` forms exist and
whether full suppression is possible; how the data-path prefix behaves.

**Non-Goals.** Object-storage prefix isolation on MinIO or S3 (not run here); row and column
grants, audit and the controlled writer (DR-0066); the other DR-0060 gates; changing any
requirement or package.

## Measured results

| Part of T5'                          | Result on the local Postgres catalog                                                                                                                                                                                                                                                      | Evidence key in `probe_results.json`                                                                  |
| ------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Reader role reads                    | A Postgres role with USAGE on the schema and SELECT on the catalog tables attaches the catalog, reads the 15 rows (count, minimum and maximum) and attaches in READ_ONLY mode.                                                                                                            | `reader_attach_and_read`, `reader_read_only_attach_read`                                              |
| Reader role writes                   | Refused in both attach forms: READ_ONLY refuses INSERT before commit ("Cannot execute statement of type INSERT ... read-only mode"); a plain attach fails at commit for INSERT, DELETE, UPDATE and CREATE TABLE; `set_option` fails with "permission denied for table ducklake_metadata". | `reader_read_only_attach_write`, `reader_plain_*`, `reader_set_option`                                |
| Catalog tables created later         | A table created after the first grant has its own `ducklake_inlined_data_2_2` table; the reader cannot read it until the grant is renewed ("permission denied for table ducklake_inlined_data_2_2"), and reads 5 rows after it. Default privileges must cover tables created later.       | `reader_query_inlined_table_before_grant`, `reader_query_inlined_table_after_grant`, `inlined_tables` |
| Statistics readable from the catalog | The reader reads `ducklake_file_column_stats` and `ducklake_table_column_stats` with plain SELECT: per-file `min_value`, `max_value`, `value_count` and per-table bounds.                                                                                                                 | `reader_reads_file_column_stats`, `reader_reads_table_column_stats`                                   |
| Inlining                             | With `DATA_INLINING_ROW_LIMIT` 100, rows are stored in the catalog's `ducklake_inlined_data_<table>_<n>` table and a role with SELECT reads them. Inlining off (limit 0) leaves no inlined table.                                                                                         | `inlined_tables`, `reader_query_inlined_table_after_grant`                                            |
| `skip_stats_columns` forms           | Per table only; takes a column name or a list of column names, stored as comma-separated column ids (`1,2`). A wildcard `*` is refused ("Column \"*\" does not exist in table \"bars\"").                                                                                                 | `skip_list_columns`, `skip_option_value`, `skip_wildcard`                                             |
| `skip_stats_columns` effect          | Applies to files written after the option is set: the earlier file keeps its recorded bounds (`price` 0.0 to 13.5, count 10) and the later file has NULL bounds with `value_count` 5.                                                                                                     | `reader_reads_file_column_stats`                                                                      |
| Full suppression                     | Listing every column (three of three) writes file statistics rows with `value_count` 3 and NULL bounds, and table statistics with NULL bounds; counts remain.                                                                                                                             | `full_suppression_file_stats`, `full_suppression_table_stats`, `full_suppression_options`             |
| Version                              | DuckLake format version 1.1 and extension `08089b16dc` under DuckDB 2.0.1; the option is stored in `ducklake_metadata` as `skip_stats_columns` with scope table.                                                                                                                          | `ducklake_version_option`, `metadata_options`                                                         |
| Prefix and data path                 | `data_path` is stored once, absolute, in catalog metadata; file paths are relative (`path_is_relative` true). Attaching with a different `DATA_PATH` is refused unless `OVERRIDE_DATA_PATH` is true; with it the reader reads the same rows.                                              | `data_files_relative`, `reader_attach_other_data_path`, `reader_attach_other_data_path_override`      |

## Decisions

- **Record the boundary as measured in part and state the conditions.** The reader role
  separates reads from writes at the catalog; the catalog is also where statistics and inlined
  rows live, so the conditions are inlining off, statistics suppressed or limited per table,
  and grants that cover tables created later.
- **Inlining stays off.** Inlining on puts row values in catalog tables that any role with
  SELECT can read; the measured row of `small` was readable after the grant. This matches the
  fusion record design's condition and the export path's `data_inlining_row_limit` 0.
- **Full suppression is listing every column, set before the writes.** There is no wildcard;
  a column added later to a suppressed table is not in the stored list. Files written before
  the option keep their bounds, and value counts remain recorded.
- **Prefix isolation is not a catalog property.** The catalog stores one absolute data path and
  relative file paths, and `OVERRIDE_DATA_PATH` lets a reader resolve them elsewhere, so prefix
  isolation belongs to the object-store identity policy (bucket default deny, prefix role),
  which this local probe did not measure.
- **DR-0060 stays accepted.** DR-0067 is added to `updated_by` and its mark is placed on the
  passage it adds; no requirement changes.

## Risks / Trade-offs

- The probe used a local filesystem data path and trust authentication; object-storage
  credentials, prefix policies and TLS are not measured here.
- The statistics and grant behaviour is of DuckDB 2.0.1 with `ducklake` `08089b16dc`; a later
  extension release may change the option forms or default grants.
- The measured reader role is a Postgres role; catalog functions and views depend on the same
  table grants.

## Open questions

- Whether the restricted catalog domain needs per-table short-lived credentials and row or
  column grants is O3, left to the owner; nothing here answers it.
