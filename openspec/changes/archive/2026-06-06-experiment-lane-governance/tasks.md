# Tasks: Experiment Lane Governance

---

## Status

- State: archived
- Progress: 12/12 completed
- Last Updated: 2026-06-06

---

## Change Preparation

- [x] 0.1 Confirm the mechanism extends the existing OpenSpec, task-worktree, control-plane, and
  branch-role model instead of adding a parallel workflow.
- [x] 0.2 Route the live requirement to `control-plane-coordination`.
- [x] 0.3 Record the official-vs-repo-local boundary and rejected branch-role alternatives.

## Specification

- [x] 1.1 Add the `control-plane-coordination` delta for experiment lane governance.
- [x] 1.2 Validate the OpenSpec change and repair any schema or formatting findings.

## Future Implementation

- [x] 2.1 Add read-only experiment status and comparison report commands.
- [x] 2.2 Define the generated matrix schema under `var/artifacts/experiments/<slug>/`.
- [x] 2.3 Add candidate task/worktree discovery from existing git worktree state.
- [x] 2.4 Add bounded mutation commands for candidate worktree creation, winner absorption, and
  loser preservation after the read-only report stabilizes.
- [x] 2.5 Add a read-only closure audit command that gates winner absorption readiness without
  mutating refs, worktrees, OpenSpec, or control-plane state.

## Verification

- [x] 3.1 Run OpenSpec validation for this change.
- [x] 3.2 Run the relevant docs/OpenSpec changed-scope gate for the edited artifacts.
