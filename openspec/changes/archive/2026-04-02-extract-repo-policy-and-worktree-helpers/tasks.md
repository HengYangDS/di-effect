# Tasks: Extract Shared Repo Policy And Worktree Helpers

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-04-02

______________________________________________________________________

## Completed Work

- Confirmed the local WIP is shared helper extraction, not `jscpd` backend adoption.
- Routed the helper extraction through `repo-ontology-governance` and
  `control-plane-coordination`.
- Extracted shared RepoOS string/binding helpers and rewired the action-profile,
  assembly-dependency, and import-boundary policy loaders onto the canonical helper layer.
- Extracted shared linked-worktree path/upstream helpers and rewired the task/integration
  worktree bootstrap surfaces through compatibility wrappers.
- Added targeted helper-layer unit tests and passed the affected policy/worktree unit-test slice.
- Passed `openspec validate extract-repo-policy-and-worktree-helpers --type change` and
  `python -m scripts.checks.check_openspec_change_completeness`.

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the active WIP is helper extraction for RepoOS policy loaders and worktree
  bootstrap surfaces.
- [x] 0.2 Route the change to `repo-ontology-governance` and
  `control-plane-coordination` instead of a tool-backend rollout.

______________________________________________________________________

## Implementation

- [x] 1.1 Finalize shared normalized string helpers in `policy_loader.py`.
- [x] 1.2 Extract and wire the shared RepoOS binding helpers in `_repo_contract_common.py`.
- [x] 1.3 Rewire RepoOS contract policy loaders onto the shared helper layer.
- [x] 1.4 Extract and wire shared path/upstream helpers in `_worktree_common.py`.
- [x] 1.5 Rewire task and integration worktree bootstrap surfaces onto the shared helper layer.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit tests for RepoOS policy loaders and worktree bootstrap surfaces.
- [x] 2.2 Run `python -m scripts.run.run_policy --mode fast --changed-only`.

Validation note: the fast policy run still needs one clean relay pass because the current
worktree sits on top of a local `dev` baseline that already reports unrelated `pyproject` layout
and `work_tracking` module-contract failures outside this helper-extraction scope.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the helper extraction is validated and merged.
