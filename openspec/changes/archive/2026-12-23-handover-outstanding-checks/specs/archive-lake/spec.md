## MODIFIED Requirements

### Requirement: The archive retires only after a clean handover

An archive dataset SHALL be reported retirable only when reconciliation is clean, every listed
file and the manifest keep their inode and SHA-256 across the check, every listed day is named as
migrated, and the dataset directory holds only the manifest and the listed partitions and files.
The check MUST write nothing, MUST work on a read-only root, and MUST name what is outstanding:
findings, missing or changed files, unexpected entries and unmigrated days.

#### Scenario: A clean archive is retirable and its files are unchanged

- **WHEN** the handover check runs on an archive whose reconciliation is clean and whose every
  listed day is named as migrated
- **THEN** it reports the dataset retirable, no entry unexpected and no day unmigrated, and every
  listed file has the same inode and SHA-256 after the check as before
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

#### Scenario: An unmigrated day keeps the archive from retiring

- **WHEN** a listed day is not named as migrated and the handover check runs
- **THEN** it reports the dataset not retirable and names that day as unmigrated
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_handover.py::test_an_unmigrated_day_keeps_the_archive_from_retiring

#### Scenario: Leftover entries keep the archive from retiring

- **WHEN** the dataset directory holds an entry the manifest does not account for, or a listed
  partition directory holds an unlisted file
- **THEN** it reports the dataset not retirable and names each entry as unexpected, leaving them
  in place
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_handover.py::test_leftover_entries_keep_the_archive_from_retiring

#### Scenario: A listed file in a listed subdirectory is accounted for

- **WHEN** a manifest entry lists a file inside a subdirectory of its partition directory
- **THEN** the handover check reports no unexpected entry and reports the dataset retirable
- Acceptance:
  tests/unit/di_effect_data/io/storage/archive/test_handover.py::test_a_listed_file_in_a_subdirectory_is_accounted_for
