# archive-lake Specification

## Purpose

Define the archive zone's dataset contract: what an archived copy of a warehouse dataset promises
about its completeness, its agreement with the warehouse, and its damage, so that a reader can tell
a verified partition from a half-written or corrupted one and a backtest never reads a copy nobody
checked.

## Requirements

### Requirement: A published partition carries the source's own digest

Every partition the manifest lists SHALL carry its row count, its watermark and a checksum over
its rows, all three computed by the source engine that wrote its files. A second engine
recomputing them over the published files MUST obtain the same three values.

#### Scenario: An exported partition reconciles

- **WHEN** a partition written by the source is listed in the manifest and the archive is
  reconciled with DuckDB
- **THEN** the manifest lists the partition with the source's row count, watermark and checksum,
  and the reconciliation finds no difference
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_reconcile.py::test_an_untouched_archive_is_clean

### Requirement: The canonical encoding is pinned and engine-independent

The manifest SHALL name the encoding and the column kinds its checksum was computed with. Two
engines encoding the same row under that encoding MUST produce the same text, including for a
value that is a rounding tie at its declared scale, a timestamp with a sub-second part, a null, an
empty string, and a string outside ASCII. A file MUST keep the declared type of each column, also
when the column holds a null.

#### Scenario: A rounding tie encodes the same in both engines

- **WHEN** a double column declared at four decimals holds `0.03125`, and the manifest checksum
  and DuckDB's checksum over the partition are compared
- **THEN** the two checksums are equal
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_encoding.py::test_a_rounding_tie_rounds_away_from_zero,
  tests/unit/di_effect_data/io/storage/archive/test_encoding.py::test_duckdb_agrees_with_the_reference_encoding_on_the_hard_cases

#### Scenario: A sub-second timestamp encodes at its own resolution

- **WHEN** a millisecond timestamp column holds `09:30:00.123`
- **THEN** both engines encode it as the same count of milliseconds since the epoch
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_encoding.py::test_duckdb_agrees_with_the_reference_encoding_on_the_hard_cases

#### Scenario: A null keeps its column's type

- **WHEN** an integer column holds a null in the archive
- **THEN** the file types the column as an integer, and both engines encode the null as an empty
  field
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_dataset.py::test_the_arrow_schema_follows_the_column_kinds,
  tests/unit/di_effect_data/io/storage/archive/test_encoding.py::test_duckdb_agrees_with_the_reference_encoding_on_the_hard_cases

### Requirement: Reconciliation recomputes every listed partition with a second engine

Reconciliation SHALL recompute the row count, watermark and checksum of every partition the
manifest lists, with DuckDB, an engine other than the one that wrote its files, and compare them
and the listed files with the manifest. It MUST report a partition whose files are missing,
unreadable or different, and MUST refuse an archive that has no manifest.

#### Scenario: An untouched archive is clean

- **WHEN** an archive is reconciled without any change to its files
- **THEN** the reconciliation reports every listed partition as checked and the archive as clean
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_reconcile.py::test_an_untouched_archive_is_clean,
  tests/unit/di_effect_data/io/storage/archive/test_reconcile.py::test_an_archive_without_a_manifest_is_refused

#### Scenario: A missing partition is reported

- **WHEN** the manifest lists a partition whose directory does not exist
- **THEN** the reconciliation reports the partition as missing and the archive as unclean
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_reconcile.py::test_a_missing_partition_is_reported

#### Scenario: A changed file is reported

- **WHEN** a published file's bytes are overwritten, or its size changes, or its rows differ from
  the manifest's digest
- **THEN** the reconciliation reports that partition as unreadable or a mismatch and the archive as
  unclean
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_reconcile.py::test_a_corrupted_file_is_reported_and_left_in_place,
  tests/unit/di_effect_data/io/storage/archive/test_reconcile.py::test_a_file_whose_rows_differ_is_a_mismatch,
  tests/unit/di_effect_data/io/storage/archive/test_reconcile.py::test_a_file_whose_size_changed_is_a_mismatch

### Requirement: Partition paths use ISO dates

A partition's directory SHALL be named `<partition column>=<yyyy-MM-dd>`, so that a reader with
Hive partitioning types the partition column as a date and prunes by it.

#### Scenario: The partition column reads back as a date

- **WHEN** the archive is read with Hive partitioning and filtered on one date
- **THEN** the partition column has the date type, and only that date's rows are returned
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_dataset.py::test_a_hive_read_types_the_partition_column_as_a_date,
  tests/unit/di_effect_data/io/storage/archive/test_dataset.py::test_a_partition_directory_is_named_with_an_iso_date

### Requirement: The archive lake is frozen

The archive lake SHALL accept no new export: its storage package SHALL provide no operation that
writes a partition or a manifest, and no archive dataset SHALL be registered in the lake catalog,
because registration transfers its files to compaction and expiry. The archive keeps its
classification, licence and read-only authorization.

#### Scenario: No export operation remains

- **WHEN** the archive package's modules and public names are read
- **THEN** the package exposes declaration, manifest reading, encoding, reconciliation and
  handover verification, and no export or writer
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_frozen.py::test_the_archive_package_exposes_no_writer

#### Scenario: The example exports nothing

- **WHEN** the archive example's pipelines are built
- **THEN** it builds only the reconciliation pipeline and no export pipeline or schedule
- Acceptance:
  tests/unit/examples/test_archive_pipelines.py::test_only_the_reconcile_pipeline_is_built

### Requirement: Reconciliation reports without changing the archive

Reconciliation SHALL be read-only: it MUST NOT hold a writer lock, rewrite the manifest, move or
delete a file, or create a directory. It MUST work against an archive root the caller can only
read, and a partition it reports MUST stay in place and stay listed.

#### Scenario: A corrupted file is reported and left in place

- **WHEN** bytes of a published file are overwritten and the archive is reconciled
- **THEN** the reconciliation reports that partition, the file and the manifest stay byte for
  byte as they were, and no directory is created
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_reconcile.py::test_a_corrupted_file_is_reported_and_left_in_place

#### Scenario: A read-only archive root reconciles

- **WHEN** the archive root and its files are read-only and the archive is reconciled
- **THEN** the reconciliation returns its report without error
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_reconcile.py::test_a_read_only_archive_root_is_reconciled

### Requirement: The archive root is configuration

The archive's root SHALL come from the caller. The archive example SHALL read it from the
environment when a step runs, so the code location loads without it, and a missing variable MUST
fail the run naming the variable.

#### Scenario: The example reads its root from the environment

- **WHEN** the example's settings are read with the archive root set, or with it unset
- **THEN** the set value becomes the settings' root, and the unset case fails naming the missing
  variable instead of falling back to a built-in value
- Acceptance:
  tests/unit/examples/test_archive_pipelines.py::test_a_missing_setting_fails_naming_its_variable,
  tests/unit/examples/test_archive_pipelines.py::test_the_settings_come_from_the_environment

### Requirement: The archive retires only after a clean handover

An archive dataset SHALL be reported retirable only when reconciliation reports every listed
partition clean and a handover check leaves every listed file's and the manifest's inode and
SHA-256 unchanged. A handover check MUST write nothing and MUST work against an archive root the
caller can only read. It MUST report the dataset not retirable when reconciliation has any finding,
a listed file is missing, or a listed file or the manifest changes during the check.

#### Scenario: A clean archive is retirable and its files are unchanged

- **WHEN** the handover check runs on an archive whose reconciliation is clean
- **THEN** it reports the dataset retirable, and every listed file has the same inode and SHA-256
  after the check as before
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_handover.py::test_a_clean_archive_is_retirable_and_its_files_are_unchanged

#### Scenario: A finding keeps the archive from retiring

- **WHEN** bytes of a listed file are overwritten and the handover check runs
- **THEN** it reports the dataset not retirable, names the finding's day, and leaves the file and
  the manifest as they were
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_handover.py::test_a_finding_keeps_the_archive_from_retiring

#### Scenario: A missing listed file keeps the archive from retiring

- **WHEN** a listed file is deleted and the handover check runs
- **THEN** it reports the dataset not retirable and its files as not unchanged, and reconciliation
  reports the partition missing
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_handover.py::test_a_missing_listed_file_keeps_the_archive_from_retiring

#### Scenario: A file changed during the check keeps the archive from retiring

- **WHEN** a listed file is rewritten while the handover check runs
- **THEN** it reports the dataset not retirable and its files as not unchanged
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_handover.py::test_a_file_changed_during_the_check_is_not_retirable

#### Scenario: A read-only archive root passes the handover check

- **WHEN** the archive root and its files are read-only and the handover check runs
- **THEN** it returns its report without error and reports the dataset retirable
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_handover.py::test_a_read_only_archive_root_passes_the_handover_check
