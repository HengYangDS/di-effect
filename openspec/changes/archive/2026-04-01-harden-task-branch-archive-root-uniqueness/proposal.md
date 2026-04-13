# Proposal: Harden task branch archive root uniqueness

______________________________________________________________________

## Why

Local-first branch cleanup now depends on archive bundles for safe retirement and closeout, but the
default archive root currently uses only a second-resolution timestamp. Two cleanup operations that
start within the same second can therefore target the same `branch-cleanup-*` directory and fail
even though each operation is otherwise valid.

This change hardens the default archive-root allocation so repeated local cleanup runs remain
preservation-safe instead of failing on a reused timestamp directory.

______________________________________________________________________

## What Changes

In scope:

- make auto-generated task-branch archive roots unique when an earlier batch already claimed the
  same timestamped path
- add focused unit coverage for repeated archive runs within the same second
- record the new local-first archive-root guarantee under `control-plane-coordination`

Out of scope:

- changing explicit `--archive-root` override semantics
- altering bundle contents or deletion ordering
- changing dirty-worktree handoff conflict behavior

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=default task-branch archive roots MUST stay unique across
  repeated local cleanup runs that start in the same second; facet:lifecycle=closeout;
  facet:surface=git-scripts

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch_archive.py`
  - `tests/unit/di_effect_tooling/test_task_branch_archive.py`

- Interfaces, migrations, or operational risks:

  - low risk; explicit archive-root overrides remain unchanged, and the new behavior only hardens
    default root allocation
