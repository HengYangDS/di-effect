# Tasks: Harden dirty task worktree handoff

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-01

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the remaining task-closeout backlog is blocked by dirty landed worktrees, not by
  missing archive/delete commands.
- [x] 0.2 Keep the scope under `control-plane-coordination`.

---

## Implementation

- [x] 1.1 Add a shared dirty task-worktree handoff helper that reuses dirty-scope capture/apply
  logic.
- [x] 1.2 Add an explicit CLI wrapper for dirty task-worktree handoff and optional landed-source
  retirement.
- [x] 1.3 Add focused unit coverage for successful handoff, refusal, and source-retirement guards.

---

## Validation

- [x] 2.1 Run targeted unit coverage for the handoff helper and CLI wrapper.
- [x] 2.2 Run `openspec validate --changes`, `git diff --check`, and module-layout checks.

---

## Closeout

- [x] 3.1 Integrate the handoff path into local `dev` and use it to retire one landed dirty task
  worktree.
