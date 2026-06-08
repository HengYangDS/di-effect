# Proposal: OpenSpec SDD Control Plane Closure

---

## Why

Multi-phase SDD/OpenSpec work can correctly close each task branch while still leaving operators
without one final batch-level checklist. The single-task workflow already covers archive, commit,
task closeout, and local verification; the missing piece is an explicit final closure pass across
the completed OpenSpec task ids.

This change documents the batch closeout loop using existing read-only audit and residue tools. It
keeps unrelated retained worktrees outside cleanup scope.

---

## What Changes

In scope:

- Add batch-level SDD/OpenSpec closure guidance to the canonical OpenSpec change workflow.
- Require final verification of completed OpenSpec task branches/worktrees after the last phase
  closeout.
- Require read-only task-closeout audit, worktree residue inspection, and `git worktree prune`
  dry-run as closure evidence.
- Update the accepted `openspec-validation` spec.

Out of scope:

- Adding a new cleanup command.
- Deleting unrelated task worktrees or branches.
- Publishing `task/*` or `integration/*` branches remotely.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-sdd-control-plane-closure; reuse=extend;
  facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local; change=the OpenSpec
  workflow defines a final batch-level local closure pass for multi-phase SDD work.

---

## Impact

- Affected code/tests:

  - `openspec/changes/README.md`.
  - The `openspec-validation` capability spec and archived change record.

- Interfaces, migrations, or operational risks:

  - This is guidance-only and uses existing local commands.
  - The workflow explicitly preserves unrelated dirty or retained worktrees.
