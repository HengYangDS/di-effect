# Proposal: Extract Shared Repo Policy And Worktree Helpers

______________________________________________________________________

## Why

Repo-local tooling currently duplicates two helper clusters that already need to stay behaviorally
aligned:

- RepoOS-aware policy loaders repeat normalized string parsing, typed asset-kind binding, and
  prefixed-id validation across action-profile, assembly-dependency, and import-boundary contracts.
- Task and integration worktree bootstrap surfaces repeat linked-worktree path conflict checks and
  accidental integration-upstream clearing logic.

The local WIP in this worktree has already started extracting those helpers, but it is not yet
formalized as an OpenSpec change package. That makes the scope easy to misread and leaves the
implementation without an explicit capability route.

______________________________________________________________________

## What Changes

In scope:

- Extract one shared RepoOS helper layer for normalized string parsing, typed binding validation,
  and prefixed-id parsing used by RepoOS-aligned policy loaders.
- Rewire action-profile, assembly-dependency, and import-boundary policy loaders to consume that
  shared helper layer.
- Extract one shared worktree helper layer for path equivalence, linked-worktree target
  availability, and accidental integration-upstream clearing.
- Rewire task and integration worktree bootstrap surfaces to consume that shared helper layer.
- Add or refresh targeted tests so helper extraction preserves current validation and worktree
  bootstrap behavior.

Out of scope:

- Adopting `jscpd` or any other external duplication backend in this increment.
- Broadly deduplicating every `_as_string*` helper across all repo policy modules.
- Changing task or integration worktree user-visible semantics beyond preserving the current
  contract through shared helpers.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: change=require RepoOS-aligned contract policy loaders to reuse one
  canonical helper layer for normalized strings, typed asset-kind binding, and prefixed-id
  validation
- `control-plane-coordination`: change=require task and integration worktree bootstrap surfaces to
  reuse one canonical path and upstream helper layer while preserving current linked-worktree
  safety semantics

If one work item diverges into separate semantic changes for RepoOS policy contracts and worktree
bootstrap semantics, split it before implementation continues.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [packages/di-effect-tooling/src/di_effect_tooling/repo/policy_loader.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy_loader.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/\_repo_contract_common.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/_repo_contract_common.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/action_profile_contracts_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/action_profile_contracts_policy.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/assembly_dependency_contracts_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/assembly_dependency_contracts_policy.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/import_boundary_contracts_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/import_boundary_contracts_policy.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/\_worktree_common.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/_worktree_common.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/integration_worktree.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/integration_worktree.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree.py)
  - `tests/unit/di_effect_tooling/test_*policy*.py`
  - `tests/unit/di_effect_tooling/test_*worktree*.py`

- Interfaces, migrations, or operational risks:

  - RepoOS policy loaders must preserve field-specific validation diagnostics after helper
    extraction.
  - Worktree helpers must preserve existing cross-platform path comparison and branch-upstream
    clearing behavior.
