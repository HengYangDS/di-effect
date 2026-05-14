# Tasks: Guard retained task worktrees during closeout

---

## Status

- State: in-progress
- Progress: 11/11 completed
- Last Updated: 2026-05-14

---

## Change Preparation

- [x] 0.1 Identify the failure mode as missing retained-worktree semantics in closeout.
- [x] 0.2 Route the behavioral delta to `control-plane-coordination`.
- [x] 0.3 Record proposal, design, and delta spec artifacts.

---

## Implementation

- [x] 1.1 Parse locked worktree rows and lock reasons from Git porcelain output.
- [x] 1.2 Carry lock metadata through task-closeout audit entries and JSON reports.
- [x] 1.3 Classify landed locked task worktrees as retained.
- [x] 1.4 Reject explicit closeout and landed retirement for retained locked worktrees.

---

## Validation

- [x] 2.1 Add focused tests for parsing, audit, closeout, and retirement behavior.
- [x] 2.2 Run focused unit tests.
- [x] 2.3 Run Ruff on changed files.
- [x] 2.4 Run OpenSpec and final closeout checks after commit succeeds.
