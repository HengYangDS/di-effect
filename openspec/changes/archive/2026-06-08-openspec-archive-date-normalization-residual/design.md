# Design: OpenSpec Archive Date Normalization Residual

---

## Context

The previous follow-up added a task-branch integration defense that normalizes replayed OpenSpec
archive directory names before promotion. A task branch that had already been closeout-ready still
replayed one stale archive directory into `dev` before that defense could affect future closeouts.

---

## Approach

Apply the same archive identity rule already used by the official archive wrapper, archive-layout
check, and task-branch replay defense:

- keep the canonical archive date prefix;
- remove the standalone compact date segment from the slug suffix;
- preserve all files inside the archived change directory byte-for-byte.

The cleanup is intentionally a single directory rename so it is easy to audit in history.

---

## Constraints

- Do not alter archived proposals, tasks, specs, or metadata contents.
- Do not introduce a second archive identity implementation.
- Keep the primary checkout clean by performing the fix in a linked `task/*` worktree.
