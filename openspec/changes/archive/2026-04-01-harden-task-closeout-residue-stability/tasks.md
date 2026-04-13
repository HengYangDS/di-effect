# Tasks: Harden Task Closeout Residue Stability

______________________________________________________________________

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the change stays within `control-plane-coordination` and does not introduce a new capability.
- [x] 0.2 Limit the hardening to stale worktree residue handling and handoff branch naming stability.

______________________________________________________________________

## Implementation

- [x] 1.1 Parse `prunable` worktree metadata and propagate it through worktree runtime state.
- [x] 1.2 Prune or ignore stale worktree residue in bootstrap, archive, retirement, and closeout flows.
- [x] 1.3 Collapse repeated terminal handoff suffixes when generating default dirty-task handoff branches.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit coverage for worktree parsing, closeout, archive, bootstrap, and dirty-task handoff flows.
- [x] 2.2 Archive the change after integration and live spec synchronization.
