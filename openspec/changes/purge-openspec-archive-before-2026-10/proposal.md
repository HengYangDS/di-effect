# Proposal

## Why

The owner asked on 2026-12-27 that every governed repository delete the OpenSpec archived
Changes dated before 2026-10-01 and keep only those from 2026-10-01 onward. This repository holds
803 archived Changes dated 2026-04-01 to 2026-07-14 under `openspec/changes/archive/`.

## What Changes

- Delete the 803 archived Change directories dated before 2026-10-01 under
  `openspec/changes/archive/`, listed in the tasks by their date range.
- Keep every archived Change dated 2026-10-01 or later (140 directories).

**BREAKING**: none to the product. The removed records stay in Git history. Files outside the
archive that cite a removed archived path stay unless a gate requires a change.

Out of scope: the active Changes, the specs under `openspec/specs/` and the other archived
Changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None (`skip_specs: true`). The Change removes archived records only.

## Impact

`openspec/changes/archive/` only.
