# Design: Fallback primary tools env local

______________________________________________________________________

## Context

The repository's linked-worktree workflow intentionally keeps the primary checkout as the local
coordination root while task worktrees isolate tracked code changes. The machine-local tools env is
normally maintained only once under the primary checkout, but the generic repo env helpers do not
currently reuse that file when a task worktree lacks its own local overlay.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- reuse the primary checkout `.env.tools.local` for task worktrees that do not define one
- keep the fallback local-first and filesystem-only
- prove the behavior through repo env and MCP template tests

**Non-Goals:**

- change readiness or provider-summary semantics
- add new env-file layering models beyond the primary-local fallback
- make the current task worktree depend on a second tracked config surface

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change fallback-primary-tools-env-local`
  - `defaults-governance` as the single live capability owner for tools env default resolution

- Repo-local extensions retained:

  - `di_effect_tooling.repo.worktree_runtime.list_git_worktrees()` remains the canonical repo-local
    helper for discovering the primary checkout
  - repo env helpers remain the canonical package-owned surface for env file selection and loading

- Rejected parallel workflow:

  - do not duplicate tools env files into each task worktree because that would reintroduce manual
    local state fan-out and drift

______________________________________________________________________

## Decisions

- Resolve the primary fallback only when the current worktree lacks its own `.env.tools.local`.
- Reuse existing worktree discovery instead of inventing another primary-root detector.
- Keep the fallback generic in `di_effect_tooling.repo.env` so MCP template rendering and other
  repo env consumers inherit the same behavior automatically.

______________________________________________________________________

## Risks / Trade-offs

- If Git worktree state cannot be read, the fallback becomes best-effort and safely degrades to the
  existing example-file path.
- Reusing the primary local env in task worktrees increases implicit coupling by design, but that
  coupling matches the repository's local-first worktree model and avoids duplicate local files.

______________________________________________________________________

## Migration Plan

- update the repo env helpers in one focused change
- validate the fallback through unit tests and defaults-governance spec delta
- keep task-worktree-specific local env files optional; no data migration is required

______________________________________________________________________

## Open Questions

- None at this scope.
