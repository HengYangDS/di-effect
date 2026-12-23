# Proposal: Handover Outstanding Checks

## Why

DR-0059 and DR-0060 retire the frozen archive only when its last dataset is migrated and
reconciled. `verify_handover` reports a dataset retirable when reconciliation is clean and the
listed files and manifest kept their inode and SHA-256, but it does not check that every listed
day was migrated to the lake, nor that the dataset directory holds nothing beside the manifest
and its listed partitions and files (old export residue such as `_writer.lock`, `_staging` or an
unlisted partition directory).

## What Changes

- **`verify_handover` takes the migrated days.** It reports the listed days the caller did not
  name as migrated.
- **Residue keeps the archive open.** It reports entries under the dataset directory the manifest
  does not account for: stray top-level entries and files inside a listed partition directory
  that its entry does not list.
- **Retirable needs everything.** A dataset is retirable only when reconciliation is clean, the
  files are unchanged, no entry is unexpected and no listed day is unmigrated.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `archive-lake`: states the widened retirement condition of the clean-handover requirement.

## Impact

`verify_handover` gains a required `migrated_days` keyword argument and `ArchiveHandover` gains
`unexpected` and `unmigrated`. Callers that relied on the earlier two-field condition must pass
the migrated days; the check still writes nothing.
