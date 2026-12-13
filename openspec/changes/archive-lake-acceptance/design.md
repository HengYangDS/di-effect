# Design: Bind Archive Lake To The Tests Its Export And Reconciliation Already Pass

## Context

The capability owns the archive zone's dataset contract: `packages/di-effect-data/src/
di_effect_data/io/storage/archive/` holds the declaration, the pinned encoding, the manifest, the
export and the reconciliation. The unit suite in `tests/unit/di_effect_data/io/storage/archive/`
runs the real export and reconciliation with DuckDB and a source double; the heavy suite in
`tests/services/heavy/test_archive_export.py` runs the contract against a real DolphinDB; the example
in `tests/unit/examples/test_archive_pipelines.py` covers the settings and the two daily steps.

Fifteen of the seventeen scenarios are observed, and two of those observations live outside the
default unit archive suite: the DolphinDB connector's unit tests assert the order-key and null
refusals, the heavy contract asserts the export's refusal, and a pyarrow integration test reads the
archive with Hive partitioning. No scenario carried an acceptance line, and two scenarios had no
observation in the default environment at all: a partition whose order columns do not identify its
rows, and a Hive read of an exported archive.

## Goals / Non-Goals

Goals:

- Every scenario names at least one test that fails when its THEN is broken.
- No requirement text or scenario changes; the capability gains acceptance lines and two tests.
- `archive-lake` joins `BOUND`.

Non-goals:

- Changing the export, the reconciliation, the encoding, the manifest or the example.
- Re-running the DolphinDB contract locally; the heavy suite remains its owner.

## The map

| Requirement | Scenario | Tests |
| --- | --- | --- |
| A published partition carries the source's own digest | An exported partition reconciles | `test_export.py::test_closed_days_are_published_and_listed`, `test_reconcile.py::test_an_untouched_archive_is_clean` |
| The canonical encoding is pinned and engine-independent | A rounding tie encodes the same in both engines | `test_encoding.py::test_a_rounding_tie_rounds_away_from_zero`, `test_encoding.py::test_duckdb_agrees_with_the_reference_encoding_on_the_hard_cases` |
| | A sub-second timestamp encodes at its own resolution | `test_encoding.py::test_duckdb_agrees_with_the_reference_encoding_on_the_hard_cases` |
| | A null keeps its column's type | `test_dataset.py::test_the_arrow_schema_follows_the_column_kinds`, `test_encoding.py::test_duckdb_agrees_with_the_reference_encoding_on_the_hard_cases` |
| The canonical order is a key | A duplicate key is refused | `test_export.py::test_a_day_whose_order_is_not_a_key_is_refused` |
| Nothing unverified becomes visible | A failed export changes nothing | `test_export.py::test_a_failure_while_staging_leaves_the_archive_unchanged` |
| | A staged file that disagrees is not published | `test_export.py::test_a_staged_file_that_disagrees_with_the_warehouse_is_not_published` |
| Re-export is idempotent and never rewrites a published partition | A repeated export yields the same manifest | `test_export.py::test_a_repeated_export_leaves_the_files_and_manifest_unchanged` |
| | A changed warehouse partition is refused | `test_export.py::test_a_changed_published_day_is_refused` |
| Only closed partitions are exported | Today's partition is left for a later run | `test_export.py::test_no_day_after_the_last_closed_one_is_exported` |
| Reconciliation recomputes every listed partition with a second engine | An untouched archive is clean | `test_reconcile.py::test_an_untouched_archive_is_clean` |
| | A missing partition is reported | `test_reconcile.py::test_a_missing_partition_is_reported_and_unlisted` |
| A disagreeing partition is quarantined and unlisted | A corrupted file is caught and quarantined | `test_reconcile.py::test_a_corrupted_file_is_quarantined_and_unlisted` |
| | The next export repairs a quarantined partition | `test_export.py::test_a_quarantined_day_is_exported_again` |
| One writer per dataset | A concurrent export is refused | `test_export.py::test_a_held_dataset_is_refused_unchanged`, `test_dataset.py::test_a_second_holder_of_a_dataset_is_refused` |
| Partition paths use ISO dates | The partition column reads back as a date | `test_export.py::test_a_hive_read_types_the_partition_column_as_a_date`, `test_dataset.py::test_a_partition_directory_is_named_with_an_iso_date` |
| The archive is configuration | The example takes its endpoints from the environment | `test_archive_pipelines.py::test_a_missing_setting_fails_naming_its_variable`, `test_archive_pipelines.py::test_the_settings_come_from_the_environment` |

## Decisions

### D1 The order-key refusal is observed through the source's contract

`ArchiveSource.digest` is declared to refuse a day whose order is not a key or whose order column
holds a null; the export calls it before staging anything and propagates the refusal. The test
supplies a source whose digest raises `ArchiveError` for one day and asserts the export fails naming
that day with no published directory and no manifest written. The export cannot re-detect the
condition without re-encoding the rows itself, which would duplicate the source's work. The real
source's checks are `test_dolphindb_archive.py::test_a_duplicate_order_key_is_refused` and
`::test_a_null_in_an_order_column_is_refused`, which bind the requirement's two clauses in the
default unit environment; the heavy contract repeats the refusal against a real warehouse. The null
clause has no export-level scenario of its own, so those source tests carry it.

### D2 The Hive read starts from a real export

The test exports two days with the existing in-memory source and then opens the archive with
DuckDB's `read_parquet(..., hive_partitioning = true)`. It asserts the partition column's SQL type is
`DATE`, that a filter on one date returns that day's row count and that day's earliest timestamp,
so the rows are that day's and not the other day's. The exact `<partition column>=<yyyy-MM-dd>`
name is bound by `test_dataset.py::test_a_partition_directory_is_named_with_an_iso_date`: DuckDB's
Hive reader accepts a non-padded date value, so the read test alone does not decide the name
format.

### D3 One scenario, two tests

The first scenario asks for the manifest's three values and for a clean reconciliation. The export
test asserts the manifest against the source's digest; the reconciliation test asserts that the same
archive verifies clean. Naming both is honest about which test observes which half. The quarantine
test performs export, reconciliation, export and reconciliation again, so the full cycle is also
covered by one test.

### D4 No product change

Every new assertion observes behaviour that exists. The mutations below show which test fails when
the behaviour changes; a failure is the intended signal.

## Risks / Trade-offs

- The order-key test proves the export refuses when the source refuses, not that every source checks.
  That boundary is stated in D1 and owned by the source's contract and the heavy suite.
- The Hive test depends on DuckDB's partition inference; a DuckDB change in how it types
  `dt=yyyy-MM-dd` would fail it, which is the signal the capability wants.
- The new tests run in the default unit environment with DuckDB; they need no pyarrow, as the export
  tests already arrange.

## Mutation plan

Each mutation is applied alone and reverted; the test named for it must fail.

- Write the manifest before the partitions it names are in place: `test_a_failure_while_publishing_leaves_the_manifest_unchanged`. The staging-failure test is not the guard for this clause: every failure it induces happens before any manifest write, so an implementation that writes the manifest before publishing survives it.
- Publish a staged partition before recomputing its digest: `test_a_staged_file_that_disagrees_with_the_warehouse_is_not_published`.
- Overwrite a listed partition whose warehouse digest changed: `test_a_changed_published_day_is_refused`.
- Accept a day after the last closed one: `test_no_day_after_the_last_closed_one_is_exported`.
- Skip the dataset's writer lock: `test_a_held_dataset_is_refused_unchanged`.
- Report a missing listed partition as clean: `test_a_missing_partition_is_reported_and_unlisted`.
- Unlist a corrupted partition without moving its files out of the published paths: `test_a_corrupted_file_is_quarantined_and_unlisted`.
- Name a partition directory with a non-ISO date: `test_closed_days_are_published_and_listed`.
- Take the archive root from a compiled value instead of the argument: `test_closed_days_are_published_and_listed`.
- Skip the staged file's digest comparison: `test_a_staged_file_that_disagrees_with_the_warehouse_is_not_published`.
- Depend on the manifest's encoding without writing it: `test_encoding.py::test_a_manifest_round_trip_keeps_its_bytes`.
- Treat an absent manifest as clean instead of refusing it: `test_reconcile.py::test_an_archive_without_a_manifest_is_refused`.

The non-ISO name is caught by the exact partition paths, not by `test_a_hive_read_types_the_partition_column_as_a_date`: DuckDB's Hive reader accepts a non-padded date value, so the type-and-value check alone does not decide the directory format. The no-compiled-address clause of "The archive is configuration" is observed only by the example's settings tests: a setting that falls back to a built-in value fails `test_a_missing_setting_fails_naming_its_variable`; the source's own endpoint is not separately asserted.
