# Tasks: Guard OpenSpec workspace consistency

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

- Added `di_effect_tooling.repo.openspec_workspace_consistency` to centralize duplicate
  active/archive slug detection and pending lifecycle mutation diagnostics.
- Extended [`scripts/checks/check_openspec_change_completeness.py`](../../../../scripts/checks/check_openspec_change_completeness.py) to fail duplicate active/archive
  slugs and explain valid post-archive empty workspaces with pending lifecycle mutations.
- Added targeted unit coverage in
  [`tests/unit/di_effect_tooling/test_openspec_workspace_consistency.py`](../../../../tests/unit/di_effect_tooling/test_openspec_workspace_consistency.py) and
  [`tests/unit/scripts/test_check_openspec_change_completeness.py`](../../../../tests/unit/scripts/test_check_openspec_change_completeness.py).
- Validated the implementation with targeted pytest coverage and the repo-local completeness check.

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the current completeness check collapses duplicate lifecycle steady states and
  valid post-archive empty workspaces into weak diagnostics.
- [x] 0.2 Route the behavior to `openspec-validation` instead of redefining lifecycle authority.

______________________________________________________________________

## Implementation

- [x] 1.1 Add one package-owned OpenSpec workspace consistency helper for active/archive slug
  overlap and pending lifecycle path diagnostics.
- [x] 1.2 Extend `check_openspec_change_completeness` to fail duplicate active/archive slugs.
- [x] 1.3 Extend `check_openspec_change_completeness` to explain valid post-archive empty
  workspaces without blocking canonical closeout commits.

______________________________________________________________________

## Validation

- [x] 2.1 Add targeted unit coverage for the new helper and completeness-check reporting paths.
- [x] 2.2 Run targeted OpenSpec and pytest validation for the changed validation surfaces.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after validation passes and the workspace-consistency behavior is
  reflected in live specs.
