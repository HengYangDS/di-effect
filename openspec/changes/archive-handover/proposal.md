# Proposal: Retire the Frozen Archive Lake Only After a Clean Handover

## Why

DR-0059, kept by DR-0060, says the existing archive lake is frozen read-only, accepts no new
export, is not registered in the lake catalog, and retires when its last dataset is migrated and
reconciled. `lake-tables-and-archive-freeze` removed the export, made reconciliation read-only and
moved the research factors job onto the lake's `curated.bars`; it stated the retirement condition
in no requirement and added no check for it. An owner retiring an archive dataset has only a
reconciliation report to go on, and nothing verifies that the check itself leaves the archive's
files untouched.

## What Changes

- **Retirement condition.** A read-only handover check reports an archive dataset retirable only
  when reconciliation reports every listed partition clean and every listed file keeps its inode
  and SHA-256 across the check. A finding, or a file that changes during the check, keeps the
  dataset from retiring; the check writes nothing and works on a read-only archive root.
- **Handover check.** `di_effect_data.io.storage.archive.handover` adds `verify_handover`,
  `ArchiveHandover` and `ArchiveFileIdentity`. The archive package stays writer-free.
- **Documentation.** The archive guide states the retirement condition and how to run the check.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `archive-lake`: adds the requirement `The archive retires only after a clean handover`; modifies
  `The archive lake is frozen` so the package surface also names the handover check.

## Impact

- New `packages/di-effect-data/src/di_effect_data/io/storage/archive/handover.py`.
- New `tests/unit/di_effect_data/io/storage/archive/test_handover.py`; `test_frozen.py` names the
  added module in the package surface.
- `docs/guides/data-platform/archive-lake.md`.

Out of scope: deleting or moving an archive dataset; registering it in the lake catalog;
comparing archive digests with the lake's stamps; migrating a production archive dataset.
