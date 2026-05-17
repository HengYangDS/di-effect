# Proposal: design-prep-terminal-slices

---

## Why

The terminal account closes the retained design-prep quarry at the path-accounting level, but
follow-up work still needs a bounded queue entry point. Without a slice report, agents either read
the full retained worktree again or choose arbitrary paths from the terminal account.

---

## What Changes

In scope:

- Add a read-only `di-effect repo task-branch design-prep-slices` command.
- Group terminal account entries by disposition, top-level path, and OpenSpec requirement.
- Keep closed material hidden by default while preserving explicit `--include-closed` inspection.
- Mark current-LTS queues, post-LTS deferred material, and manual review as distinct actions.
- Write a bounded JSON report for agent and human continuation.

Out of scope:

- Absorbing design-prep files.
- Creating implementation tasks automatically.
- Deleting the retained design-prep worktree.
- Promoting P312/post-LTS material to current runtime support.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=design-prep-terminal-slice-queue; reuse=extend;
  change=terminal design-prep account gains a bounded slice queue report for future absorption;
  facet:lifecycle=runtime; facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.task_branch.design_prep.slices`
  - `di_effect_tooling.repo.task_branch.cli.design_prep.slices`
  - command-plane registry extension
  - focused unit and CLI help tests

- Operational risks:

  - The command is read-only and writes only a coordination report.
  - It does not make queued or deferred material current support.
