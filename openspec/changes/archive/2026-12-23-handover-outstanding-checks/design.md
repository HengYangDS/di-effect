# Design: Handover Outstanding Checks

## Context

`di_effect_data.io.storage.archive.handover` reports whether a frozen archive dataset may
retire. It reads the manifest once, reconciles every listed partition between two reads of the
listed files' inode and SHA-256 and the manifest's inode and SHA-256, and reports `retirable`
from a clean reconciliation and unchanged files. The archive retires only when its last dataset
is migrated and reconciled, and old exports left residue (`_writer.lock`, `_staging`,
`_quarantine`) that reconciliation deliberately ignores.

## Goals / Non-Goals

### Goals

- Report listed days the caller did not name as migrated.
- Report entries under the dataset directory the manifest does not account for.
- Require both for `retirable`, keeping the check read-only.

### Non-Goals

- Deleting residue or unmigrated days: the check only reports.
- Validating that a named migrated day exists in the manifest or is a date: an extra or absent
  entry cannot make a dataset retirable that would otherwise be open.
- Checking inside the lake: migration belongs to the lake's export.

## Decisions

- **`migrated_days` is a required keyword argument.** A default would let a caller who forgot the
  migrated days retire a dataset silently; naming the days is the caller's statement of what was
  migrated and reconciled.
- **`unexpected` covers the dataset directory only.** Top-level entries other than the manifest
  and the listed partition directories are reported, as is any entry inside a listed partition
  directory that is neither a listed file nor a directory leading to one. A listed file in a
  subdirectory is therefore accounted for.
- **`retirable` is derived from the fields**, so the report states what is outstanding rather
  than only that the dataset is not retirable.

## Risks / Trade-offs

- **The signature change breaks callers.** Only the guide and the tests call `verify_handover`;
  both are updated.
- **A stray directory leading to a listed file is allowed.** Only the directories on the path to
  a listed file are accounted for; any other entry stays unexpected.
