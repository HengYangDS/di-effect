# Tasks: Dedupe tooling pyproject runtime dependencies

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the duplicate dependency is metadata drift, not an intentional multi-marker pair.
- [x] 0.2 Route the change to `package-isolation` instead of broadening proof or MCP ownership.
- [x] 0.3 Record lightweight design notes because the change stays within one package metadata
  surface.

______________________________________________________________________

## Implementation

- [x] 1.1 Remove the duplicate `pyyaml>=5.4` entry from
  `packages/di-effect-tooling/pyproject.toml`.
- [x] 1.2 Stage the pyproject fix together with the OpenSpec delta in the cleanup task worktree.

______________________________________________________________________

## Validation

- [x] 2.1 Run `python -m scripts.checks.check_pyproject_layout --package di-effect-tooling`.
- [x] 2.2 Run `python -m scripts.checks.check_module_dependency_contracts`.
- [x] 2.3 Commit through the pre-commit gate and integrate the task worktree through
  `integration/dev`.
