# Proposal: Preserve OpenSpec Archive Scenarios

---

## Why

The official archive command can apply a `## MODIFIED Requirements` delta by replacing the matching
live requirement block with only the scenarios present in the delta. When a delta is additive, this
can silently drop unrelated existing scenarios from the same requirement. The repo-local
`live-spec-diff` guard catches the deletion after the fact, but the wrapper should prevent or repair
the damage before closeout.

---

## What Changes

In scope:

- Snapshot live specs before official archive.
- After a successful archive, preserve pre-existing scenarios in modified requirements unless the
  delta explicitly declares removal or rename semantics.
- Keep the existing live-spec-diff guard as the final fail-closed check.
- Add unit tests for the preservation merge and wrapper sequencing.

Out of scope:

- Replacing the official OpenSpec archive implementation.
- Changing explicit `## REMOVED Requirements` or `## RENAMED Requirements` semantics.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: subject=openspec-archive-scenario-preservation; reuse=extend; change=official
  archive wrapper preserves unrelated scenarios for additive modified-requirement deltas

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/official.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/archive/**`
  - `tests/unit/di_effect_tooling/openspec/cli/test_official.py`
  - `tests/unit/di_effect_tooling/repo/openspec_spec/cli/archive/test_preservation.py`

- Interfaces, migrations, or operational risks:

  - No command-line interface change.
  - Additive archive behavior becomes safer by restoring same-requirement scenarios that the
    official archive output did not intentionally remove.
