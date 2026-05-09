# Tasks: Guard OpenSpec workspace consistency

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-01

---

## Completed Work

- Added `di_effect_tooling.repo.openspec_change.surface.workspace_consistency` to centralize
  duplicate active/archive slug detection and pending lifecycle mutation diagnostics.
- Extended `packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/checks`
  `change_completeness.py` ([source][ref-1]) to fail duplicate active/archive slugs and explain
  valid post-archive empty workspaces with pending lifecycle mutations.
- Added targeted unit coverage in `tests/unit/di_effect_tooling/repo/openspec_change/surface`
  `test_workspace_consistency.py` ([source][ref-2]) and
  `tests/unit/di_effect_tooling/repo/openspec_spec/cli/test_openspec_commands.py` ([source][ref-3]).
- Validated the implementation with targeted pytest coverage and the repo-local completeness check.

---

## Change Preparation

- [x] 0.1 Confirm the current completeness check collapses duplicate lifecycle steady states and
  valid post-archive empty workspaces into weak diagnostics.
- [x] 0.2 Route the behavior to `openspec-validation` instead of redefining lifecycle authority.

---

## Implementation

- [x] 1.1 Add one package-owned OpenSpec workspace consistency helper for active/archive slug
  overlap and pending lifecycle path diagnostics.
- [x] 1.2 Extend `check_openspec_change_completeness` to fail duplicate active/archive slugs.
- [x] 1.3 Extend `check_openspec_change_completeness` to explain valid post-archive empty workspaces
  without blocking canonical closeout commits.

---

## Validation

- [x] 2.1 Add targeted unit coverage for the new helper and completeness-check reporting paths.
- [x] 2.2 Run targeted OpenSpec and pytest validation for the changed validation surfaces.

---

## Closeout

- [x] 3.1 Archive the change after validation passes and the workspace-consistency behavior is
  reflected in live specs.

[ref-1]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/checks/change_completeness.py
[ref-2]: ../../../../tests/unit/di_effect_tooling/repo/openspec_change/surface/test_workspace_consistency.py
[ref-3]: ../../../../tests/unit/di_effect_tooling/repo/openspec_spec/cli/test_openspec_commands.py
