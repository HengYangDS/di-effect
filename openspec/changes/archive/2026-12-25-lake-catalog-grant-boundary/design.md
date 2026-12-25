# Design: What the Postgres DuckLake Catalog Can Enforce for Row and Column Grants

## Context

DR-0060's gate list carries row, column and purpose grants as open question O3 for the owner.
DR-0067 measured the catalog reader role, statistics and inlining on Postgres and stated that
row and column grants belong to DR-0066 and O3; the fusion record design names the enforcement
points to test (catalog role with views or row-level security) and states that row and column
level authorization is absent in Iceberg and Polaris too. `proposal.md` states why the record
changes; DR-0074 records the results. This design carries what the probe measured and what
stays open. No requirement, package or behaviour changes.

The probe used DuckDB 2.0.1 with the bundled `ducklake` extension `08089b16dc` and a throwaway
PostgreSQL 17.12 cluster over loopback, on 2026-12-25. A writer role `lake_writer` owned database
`lake` and built a table `bars` (trade_date DATE, symbol VARCHAR, price DECIMAL(10,2), qty INT)
partitioned by `trade_date`: three commits, one file per partition, holding 2026-12-01 (AAA 10,
BBB 20), 2026-12-02 (AAA 30, CCC 40) and 2026-12-03 (BBB 50). A reader role `lake_reader` had
USAGE on the schema and SELECT on all catalog tables. The probe then applied Postgres column
privileges, row-level security and a filtered view to the catalog tables and recorded what the
reader saw through DuckLake and through the catalog directly; a second database `lakev` carried
the view test. The script and raw results are in `build/evidence/lake-grant-boundary/`:
`probe.py` and `probe_results.json`.

## Goals / Non-Goals

**Goals.** Measure whether Postgres column privileges, row-level security and a filtered view
on the DuckLake catalog tables restrict a catalog reader's columns or rows; what they break;
and what remains visible.

**Non-Goals.** The owner's O3 decision; purpose grants; masking inside data files; the object
store; a second host; and any requirement or package change.

## Measured results

| Part                            | Result on this host                                                                                                                                                                                                                                                                                                            | Evidence key                                                                                                                  |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------- |
| Baseline                        | The reader attached and read 5 rows, `sum(qty)` 150: 2026-12-01 two rows (30), 2026-12-02 two rows (70), 2026-12-03 one row (50).                                                                                                                                                                                              | `baseline_count`, `baseline_days`                                                                                             |
| Column privilege on data file   | With SELECT on `ducklake_data_file` limited to four columns (data_file_id, table_id, path, path_is_relative), attach and read failed: "Failed to get data file list from DuckLake: Failed to prepare COPY: ERROR: permission denied for table ducklake_data_file". DuckLake reads the catalog through COPY of the whole table. | `colpriv_data_file_subset_attach_read`                                                                                        |
| Column privilege on statistics  | With SELECT on `ducklake_file_column_stats` limited to five columns (hiding min_value and max_value), an unfiltered count and sum worked (5 rows, 150) and a filtered query on symbol AAA failed with permission denied for table ducklake_file_column_stats: the filter needs the statistics columns.                         | `colpriv_stats_hidden_bounds_attach_read`, `colpriv_stats_hidden_bounds_filtered`                                             |
| Row-level security by partition | A row policy on `ducklake_data_file` allowing only files of partition value 2026-12-01 made the reader's DuckLake read return 2 rows, `sum(qty)` 30, only 2026-12-01; a query naming 2026-12-02 returned 0; the reader's direct catalog query saw 1 file row. After the policy was dropped the count returned to 5.            | `rls_day1_count`, `rls_day1_days`, `rls_day1_hidden_partition_query`, `rls_day1_reader_direct_data_file`, `rls_dropped_count` |
| File granularity                | The visible file holds AAA and BBB; the reader's query returned both symbols (AAA 10, BBB 20). The catalog filter is per data file (per partition and commit), not per row inside a file.                                                                                                                                      | `rls_day1_symbols_in_visible_file`                                                                                            |
| Statistics leak                 | Under the data-file policy the reader's direct catalog query still saw `ducklake_file_column_stats` rows for all 3 files (12 rows) and `ducklake_table_column_stats` bounds across all partitions (price 1.50 to 5.50, symbol AAA to CCC, trade_date 2026-12-01 to 2026-12-03).                                                | `rls_day1_reader_direct_stats`, `rls_day1_reader_direct_table_column_stats`                                                   |
| Filtered view                   | A view replacing `ducklake_data_file` with the same partition filter gave the reader 2 rows, `sum(qty)` 30, only 2026-12-01. The view is auto-updatable: the writer's insert through it with a 2026-12-01 row succeeded (3 rows visible after) and after the view was removed the full 6 rows, 249, was read.                  | `view_day1_count`, `view_day1_days`, `view_writer_insert`, `view_after_writer_insert_count`, `view_removed_count`             |
| Reader write                    | With the catalog role only selecting, the reader's insert failed at commit ("Failed to commit DuckLake transaction").                                                                                                                                                                                                          | `rls_day1_reader_write_refused`                                                                                               |

## Decisions

- **Postgres column privileges are not a working column-grant control for DuckLake.** DuckLake
  reads the catalog tables with COPY of the whole table, so any column subset breaks attach and
  read; limiting statistics columns breaks filtered queries that use them.
- **Row-level security on the data-file table enforces a partition-level row filter.** It
  filters which data files a reader's DuckLake session sees; queries against hidden partitions
  return 0. It is file granularity: all rows of a visible file are visible, so a row filter
  inside a file is not enforceable through the catalog.
- **The statistics tables stay outside that filter.** Bounds for hidden partitions remain
  readable unless the statistics tables are filtered too; this probe did not test policies on
  them.
- **A filtered view in place of a catalog table also works for reads**, and because a simple
  view is auto-updatable the writer can insert through it; a view is not a write boundary.
- **Purpose grants and column masking inside data files are not catalog properties.** They stay
  with the policy list, the query gateway and redaction (DR-0066); the owner's O3 decision is
  unchanged by this measurement.
- **DR-0060 stays accepted.** DR-0074 is added to `updated_by` and its mark is placed on the
  passage it adds; no requirement changes.

## Risks / Trade-offs

- The probe tested one partitioned table, a local data path and one host; the statistics leak
  under data-file policies and what policies on the statistics tables would hide were not
  measured.
- A row filter keyed on a non-partition column would need a file whose rows share that value
  (one commit per value) or cannot be expressed; not tested.
- The auto-updatable view let the writer insert through it; a view with a check option or a
  read-only role for the writer was not tested.

## Open questions

None for this record. O3 stays with the owner.
