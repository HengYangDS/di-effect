---
subject: di-effect:decision:lake-catalog-grant-boundary
role: decision
state: canonical
decision_id: DR-0074
decision_status: accepted
date: 2026-12-25
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0074: What the Postgres DuckLake Catalog Can Enforce for Row and Column Grants

## Context

DR-0060 lists the catalog authorization boundary among the gates that bound the accepted
direction, and the gate list still carries row, column and purpose grants as open question O3
for the owner. DR-0067 measured the reader role, statistics and inlining on a Postgres catalog
and stated that row and column grants belong to DR-0066 and O3; DR-0073 left them unmeasured.
The fusion record design names the enforcement points to test (catalog role with views or
row-level security) and states that row and column level authorization is absent in Iceberg and
Polaris as well. On 2026-12-25 the owner asked to continue the DR-0060 gate measurement. This
record states what Postgres column privileges, row-level security and a filtered view on a
DuckLake catalog can and cannot enforce for a catalog reader.

## Decision

**On a Postgres DuckLake catalog column privileges are not a working column-grant control,
row-level security on the data-file table enforces a partition-level filter at file
granularity, the statistics tables stay outside that filter, a filtered view works for reads
and is auto-updatable, and purpose grants and masking inside data files are not catalog
properties.**

- **Setup.** DuckDB 2.0.1 with its bundled `ducklake` extension `08089b16dc` against a throwaway
  PostgreSQL 17.12 cluster over loopback. A writer role owned a table `bars` (trade_date DATE,
  symbol VARCHAR, price DECIMAL(10,2), qty INT) partitioned by `trade_date`: three commits, one
  file per partition, holding 2026-12-01 (AAA 10, BBB 20), 2026-12-02 (AAA 30, CCC 40) and
  2026-12-03 (BBB 50). A reader role had USAGE on the schema and SELECT on all catalog tables;
  it read 5 rows, `sum(qty)` 150, across the three days.
- **Column privilege on the data-file table.** With SELECT on `ducklake_data_file` limited to
  four columns (data_file_id, table_id, path, path_is_relative), the reader's attach and read
  failed: "Failed to get data file list from DuckLake: Failed to prepare COPY: ERROR: permission
  denied for table ducklake_data_file". DuckLake reads the catalog tables with COPY of the whole
  table, so a column subset breaks attach and read.
- **Column privilege on the statistics table.** With SELECT on `ducklake_file_column_stats`
  limited to five columns (hiding min_value and max_value), an unfiltered count and sum worked
  (5 rows, 150) and a filtered query on symbol AAA failed with permission denied for table
  ducklake_file_column_stats: the filter uses the statistics columns.
- **Row-level security by partition.** A row policy on `ducklake_data_file` allowing only files
  of partition value 2026-12-01 made the reader's DuckLake read return 2 rows, `sum(qty)` 30,
  only 2026-12-01; a query naming 2026-12-02 returned 0; the reader's direct catalog query saw
  1 file row. After the policy was dropped the count returned to 5.
- **File granularity.** The visible file holds AAA and BBB and the reader's query returned both
  (AAA 10, BBB 20). The catalog filter is per data file (per partition and commit), not per row
  inside a file; a row filter inside one file cannot be expressed through the catalog.
- **Statistics leak under the data-file policy.** The reader's direct catalog query still saw
  `ducklake_file_column_stats` rows for all 3 files (12 rows) and `ducklake_table_column_stats`
  bounds across all partitions (price 1.50 to 5.50, symbol AAA to CCC, trade_date 2026-12-01 to
  2026-12-03). Policies on the statistics tables would be needed; this probe did not test them.
- **Filtered view.** A view replacing `ducklake_data_file` with the same partition filter gave
  the reader 2 rows, `sum(qty)` 30, only 2026-12-01. The simple view is auto-updatable: the
  writer's insert through it with a 2026-12-01 row succeeded (3 rows visible after), and after
  the view was removed the full 6 rows, 249, was read. A view is not a write boundary.
- **Reader write.** With the catalog role only selecting, the reader's insert failed at commit
  ("Failed to commit DuckLake transaction").
- **Purpose and masking.** Postgres has no catalog mechanism keyed on purpose, and data values
  live in Parquet files rather than catalog rows; purpose grants and masking inside data files
  are not catalog properties and stay with the policy list, the query gateway and redaction
  (DR-0066).

**What follows for the accepted direction.** Column-level catalog privileges are not a usable
control and file/partition-level row grants can be enforced through Postgres row-level security
on `ducklake_data_file` or a filtered view, with the statistics tables filtered separately; row
filters inside a file, column masking and purpose stay with the gateway and policy list. The
Iceberg route does not supply row or column authorization either. O3 remains the owner's
decision and this record does not answer it.

## Alternatives Rejected

- **Treating Postgres column privileges as a column-grant mechanism for DuckLake.** Any column
  subset on the data-file table breaks attach and read, and hiding the statistics columns
  breaks filtered queries.
- **Reading the data-file row policy as row-level enforcement.** It filters data files; all rows
  of a visible file are returned, so rows inside a file are not separated.
- **Assuming a data-file policy hides the statistics.** The statistics tables still showed
  bounds for hidden partitions.
- **Treating a filtered view as a write barrier.** The simple view is auto-updatable and the
  writer inserted through it.
- **Reading this measurement as the answer to O3.** It records what the catalog can enforce;
  whether row, column and purpose grants are first-slice requirements stays with the owner.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0061, DR-0065, DR-0067, DR-0068,
DR-0069, DR-0070, DR-0071, DR-0072, DR-0073 and DR-0074, and the passage DR-0074 adds under
Evidence and Revisit carries "(Added to by DR-0074.)" with its link; the rest of DR-0060 stays
in force. No requirement, package or behaviour changes; the specifications keep DR-0060's
direction.

Still unmeasured: HA stream write rate; licence billing for a paid edition; the DolphinDB server
on a second host; and a physical second host or wide-area network. Row and column grants are
measured here for what the Postgres catalog can enforce; O3 stays with the owner.

## Evidence and Revisit

The repository owner asked on 2026-12-25 to continue the DR-0060 gate measurement, and the
Change `lake-catalog-grant-boundary` ran and records the measurement. Measured on one host on
2026-12-25 with DuckDB 2.0.1, its bundled `ducklake` extension `08089b16dc` and a throwaway
local PostgreSQL 17.12 cluster over loopback. The script and raw results are in the ignored
local evidence directory `build/evidence/lake-grant-boundary/`: `probe.py` and
`probe_results.json`.

Revisit when a gate reports (HA stream write rate, paid licence billing, a second-host server);
when a DuckLake release changes how it reads the catalog or adds row and column authorization;
or when the owner answers O3.
