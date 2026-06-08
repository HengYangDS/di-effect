# Design: OpenSpec Archive Date Normalization Follow-up

---

## Context

`di-effect repo openspec official archive` now normalizes newly generated archive directory names,
but task-branch closeout can replay commits that were authored before that normalization existed.
Those replayed commits can introduce `openspec/changes/archive/YYYY-MM-DD-...-YYYYMMDD/`
directories after the official archive wrapper has already run.

---

## Approach

The task-branch integration workflow keeps the dedicated integration worktree as the mutation
surface. After replaying source commits and before fast-forwarding the primary branch, it scans
`openspec/changes/archive/` in the integration worktree and applies the same archive directory
identity helper used by the official archive wrapper and archive-layout check.

When the scan renames one or more archive directories, integration stages only
`openspec/changes/archive/` and creates a closeout-owned commit:

```text
fix(openspec): normalize replayed archive date suffixes
```

That keeps the primary checkout clean and makes the normalization auditable as part of the local
closeout result.

---

## Constraints

- Only standalone valid compact date segments such as `20260608` are removed.
- Semantic numeric tokens such as `python312`, `python314`, or `arm64` remain unchanged.
- The generated commit is created only when replayed archive directories actually need
  normalization.
- Target path collisions fail closed instead of overwriting an existing archive directory.
