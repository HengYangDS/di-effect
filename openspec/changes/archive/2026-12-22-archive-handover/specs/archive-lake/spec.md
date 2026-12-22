## ADDED Requirements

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

## MODIFIED Requirements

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
