# Proposal: design-prep-resolution-ledger

---

## Why

`design-prep-slices` turns the retained quarry into bounded work queues, but a queue still needs a
durable way to close individual paths without mutating the retained dirty worktree. Some queued
design facts are stale or superseded by current command-plane contracts; copying them would regress
`dev`, while leaving them unaccounted keeps the active queue noisy.

---

## What Changes

In scope:

- Add a tracked design-prep resolution ledger.
- Apply resolution decisions to terminal and slice reports.
- Expose `di-effect repo task-branch design-prep-resolutions`.
- Seed the ledger with the first obvious stale/superseded design facts.

Out of scope:

- Mutating or deleting the retained design-prep worktree.
- Bulk resolving full top-level slices.
- Promoting post-LTS material into current py36+ support.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=design-prep-resolution-ledger; reuse=extend; change=terminal
  design-prep queues gain tracked per-path resolution decisions; facet:lifecycle=runtime;
  facet:surface=cli,schema,docs

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.task_branch.design_prep.resolutions`
  - `di_effect_tooling.repo.task_branch.design_prep.terminal`
  - command-plane registry extension
  - focused unit and CLI help tests

- Operational risks:

  - The ledger can close queued material, so entries require explicit decision, reason, and
    evidence.
  - The mechanism is read-only with respect to the retained design-prep worktree.
