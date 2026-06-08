# Design: OpenSpec Live Diff Primary Scope

---

## Context

The primary checkout is a coordination root. Its `dev` branch can be ahead of `origin/dev` after
local task closeouts, so using `origin/dev...HEAD` makes `live-spec-diff` scan unrelated local
history.

---

## Decisions

### Treat primary dev as no-range local inspection

When `git_head_branch(root)` is `dev`, `_base_ref` returns an empty string. The guard still checks
staged, unstaged, and untracked OpenSpec files.

### Preserve task branch behavior

Task branches without an upstream continue to use `dev` as their comparison base. That keeps task
worktree closeout checks strict.

---

## Consequences

- Primary final gates are stable even when local `dev` is ahead of its upstream.
- Task and submit workflows remain the surfaces for range-based live-spec-diff checks.
