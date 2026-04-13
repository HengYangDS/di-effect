# Proposal: Guard OpenSpec workspace consistency

______________________________________________________________________

## Why

The current repo-local OpenSpec completeness check only inspects active change folders.
That leaves two materially different states looking too similar to operators:

- an invalid steady state where the same change slug exists under both
  [`openspec/changes/`](../README.md) and [`openspec/changes/archive/`](../archive/README.md)
- a valid but temporary post-archive workspace where `openspec list` is empty because the
  working tree already moved lifecycle files out of the active set before the closeout commit

The repository should fail the impossible steady state and explain the temporary closeout
state explicitly instead of collapsing both cases into an unhelpful "no active change folders"
message.

______________________________________________________________________

## What Changes

In scope:

- add one package-owned helper that derives active/archive slug overlap and pending
  [`openspec/changes/`](../README.md) lifecycle mutations from the current workspace
- extend `check_openspec_change_completeness` to fail when one slug appears in both the
  active and archived sets
- extend `check_openspec_change_completeness` to explain why `openspec list` is empty when
  the workspace is in a valid post-archive, pre-commit closeout state
- add regression coverage for duplicate-slug failures and pending-closeout diagnostics

Out of scope:

- redefining official `openspec` CLI lifecycle semantics
- blocking canonical archive commits solely because [`openspec/changes/`](../README.md) lifecycle files are
  still uncommitted in the workspace
- changing archive folder naming or the live capability taxonomy

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: change=repo-local OpenSpec validation and completeness reporting MUST
  reject duplicate active-and-archived change slugs while explaining empty active sets during
  valid post-archive workspace transitions; facet:lifecycle=validation,archive;
  facet:surface=cli; facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_workspace_consistency.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_workspace_consistency.py)
  - [`scripts/checks/check_openspec_change_completeness.py`](../../../../scripts/checks/check_openspec_change_completeness.py)
  - [`tests/unit/di_effect_tooling/test_openspec_workspace_consistency.py`](../../../../tests/unit/di_effect_tooling/test_openspec_workspace_consistency.py)
  - [`tests/unit/scripts/test_check_openspec_change_completeness.py`](../../../../tests/unit/scripts/test_check_openspec_change_completeness.py)
  - [`openspec/specs/openspec-validation/spec.md`](../../specs/openspec-validation/spec.md)

- Interfaces, migrations, or operational risks:

  - no official OpenSpec interface changes; repo-local diagnostics become stricter for invalid
    duplicate-slug steady states and more explicit for post-archive workspace transitions
