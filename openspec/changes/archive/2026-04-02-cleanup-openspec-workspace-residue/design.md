# Design: Clean Up OpenSpec Workspace Residue

______________________________________________________________________

## Context

The current repository has three distinct signals for OpenSpec lifecycle state:

- official `openspec list`, which inspects the workspace filesystem
- repo-local completeness validation, which checks active change artifacts
- Git state, which ignores empty directories entirely

When the primary checkout keeps only directory shells under `openspec/changes/<slug>/`, those
signals diverge. The official CLI reports an active change, repo-local validation fails the change
as incomplete, and Git still claims the checkout is clean.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- provide one repo-root maintenance command that reports and optionally removes fileless active-change shells
- keep cleanup conservative so file-backed active changes remain untouched
- document the residue pattern as additive repo-local governance rather than a new lifecycle dialect

**Non-Goals:**

- override or wrap official `openspec list`
- auto-close or archive real changes
- mutate sibling task worktrees from the primary checkout

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec list`
  - `openspec validate`
  - `openspec archive`

- Repo-local extensions retained:

  - `check_openspec_change_completeness` for workspace-local artifact validation
  - `cleanup_openspec_workspace_residue` for fileless-shell detection and cleanup in the current checkout

- Rejected parallel workflow:

  - teaching archive closeout to silently delete unrelated workspace shells, because that would hide local residue behind a lifecycle command that is supposed to operate on one explicit change slug

______________________________________________________________________

## Decisions

- decision: add a dedicated maintenance command anchored to `repo_root()` so cleanup does not depend on ambient MCP or editor cwd state.
- decision: classify only fileless active-change directories as removable residue.
- decision: keep cleanup opt-in behind `--apply`; check mode writes a JSON report and can fail in `--strict` mode.
- decision: document the residue pattern in the OpenSpec change workflow README instead of inventing a second lifecycle status.

______________________________________________________________________

## Risks / Trade-offs

- risk: an intentionally created directory-only placeholder change would be removed in apply mode.
  mitigation: cleanup is fileless-only and explicit; file-backed active changes remain untouched.
- risk: operators may expect official `openspec list` to stop showing shells automatically.
  mitigation: keep the boundary explicit in docs and verify cleanup through targeted tests.

______________________________________________________________________

## Migration Plan

- add the cleanup command and unit tests
- update live capability specs and workflow docs
- run the cleanup command in the primary checkout to remove the current ghost shell residue
- verify official and repo-local OpenSpec views agree afterward

______________________________________________________________________

## Open Questions

- None.
