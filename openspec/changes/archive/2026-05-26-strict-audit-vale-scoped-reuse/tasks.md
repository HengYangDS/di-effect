# Tasks: Strict Audit Vale Scoped Reuse

---

## Status

- State: archived
- Progress: 6/6 completed
- Last Updated: 2026-05-26

---

## 1. Implementation

- [x] 1.1 Add a Vale-only scoped strict-audit cache reuse path.
- [x] 1.2 Require previous clean cache, matching runtime fingerprint, and clean worktree before
  scoped reuse.
- [x] 1.3 Preserve normal full-audit fallback and normal cache update semantics.
- [x] 1.4 Add focused unit tests for scoped reuse and Vale-scope filtering.

## 2. Validation

- [x] 2.1 Run focused strict-audit tests.
- [x] 2.2 Run OpenSpec, strict-audit cache, layout, and changed-scope policy gates.
