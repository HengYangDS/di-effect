# Tasks: Fix coordination carriers and preflight

---

## Status

- State: archived
- Progress: 17/17 completed
- Last Updated: 2026-05-16

---

## Change Preparation

- [x] 0.1 Confirm the failure class is local coordination carrier and mutation preflight safety.
- [x] 0.2 Route the behavioral delta to `control-plane-coordination`.
- [x] 0.3 Record proposal, design, and delta spec artifacts.

---

## Implementation

- [x] 1.1 Bound Chronicle high-cardinality reference fields at write time.
- [x] 1.2 Bound legacy Chronicle rows at load time without rewriting the source file.
- [x] 1.3 Add explicit dry-run-capable Chronicle physical compaction.
- [x] 1.4 Bound generated board task file previews.
- [x] 1.5 Archive stale file-backed presence before live coordination awareness.
- [x] 1.6 Fail closed on dirty peer worktrees and current worktree mutation-disabled markers.

---

## Validation

- [x] 2.1 Run focused unit tests for Chronicle, compact, board, presence, readiness, and worktree
  bootstrap behavior.
- [x] 2.2 Run Ruff on changed Python files.
- [x] 2.3 Run changed-only runtime floor portability and whitespace checks.
- [x] 2.4 Run `di-effect control-plane compact` help and dry-run JSON smoke checks.
- [x] 2.5 Harden and type-check plain compact summary payload handling.
- [x] 2.6 Derive mutation-disabled recovery command text from command-plane helpers.
- [x] 2.7 Route mutation-disabled recovery command text through the task-worktree post-create owner
  boundary.

---

## Closeout

- [x] 3.1 Keep closeout pending until the dirty CI task worktree is resolved.
