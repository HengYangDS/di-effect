# Design: Extract Shared Repo Policy And Worktree Helpers

______________________________________________________________________

## Goals

- Keep RepoOS contract validation behavior aligned across action-profile, assembly-dependency, and
  import-boundary policy loaders.
- Keep task and integration worktree bootstrap behavior aligned across path-target and upstream
  repair checks.
- Reduce local duplication without widening change scope into unrelated policy loaders or workflow
  rewrites.

______________________________________________________________________

## Non-Goals

- Adopting `jscpd`, `semgrep`, or another external duplication tool in this increment.
- Normalizing every string/list parsing helper under `di_effect_tooling.repo`.
- Changing the user-facing workflow for task worktree bootstrap or integration worktree replay.

______________________________________________________________________

## Proposed Design

### RepoOS Contract Helpers

- Keep generic TOML loading in
  [policy_loader.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy_loader.py).

- Extend `policy_loader` only with the generic normalized string helpers that are already being
  introduced in this worktree.

- Add
  [\_repo_contract_common.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/_repo_contract_common.py)
  for RepoOS-specific typed binding helpers:

  - asset-kind prefix index loading
  - surface-role to asset-kind binding validation
  - prefixed-id validation and suffix parsing

- Rewire only the RepoOS-aligned policy modules that currently duplicate those helpers:

  - `action_profile_contracts_policy.py`
  - `assembly_dependency_contracts_policy.py`
  - `import_boundary_contracts_policy.py`

### Worktree Helpers

- Add
  [\_worktree_common.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/_worktree_common.py)
  as a pure helper module for:

  - path equivalence checks
  - linked-worktree target availability checks
  - branch-upstream resolution and clearing when the upstream still points at the integration
    branch

- Rewire only the task and integration worktree bootstrap surfaces to use those helpers:

  - `task_worktree.py`
  - `integration_worktree.py`

______________________________________________________________________

## Sequencing

1. Land the formal OpenSpec change package so the helper extraction has an explicit semantic route.
1. Finish the shared RepoOS helper extraction and rewire the three RepoOS policy modules.
1. Finish the shared worktree helper extraction and rewire task/integration worktree surfaces.
1. Refresh targeted unit coverage and run the fast policy lane.

______________________________________________________________________

## Risks And Checks

- Helper extraction can accidentally flatten or rename diagnostics. Validation must assert that the
  offending field names stay visible.
- Path equality and upstream clearing are cross-platform sensitive. Worktree tests must preserve the
  current `Path.resolve()` plus normalized-case comparison behavior.
- If the worktree helper extraction starts pulling in unrelated handoff or retirement surfaces, the
  change should be split before more code moves.
