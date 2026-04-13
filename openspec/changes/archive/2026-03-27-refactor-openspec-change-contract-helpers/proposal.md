# Proposal: Refactor OpenSpec Change Contract Helpers

______________________________________________________________________

## Why

Repo-local OpenSpec tooling currently duplicates proposal-capability parsing, `tasks.md`
status parsing, and archive-result inspection across routing, completeness, and archive
closeout entrypoints. The duplication makes lifecycle diagnostics drift and forces the same
change-folder contract rules to be reimplemented in multiple places.

This change extracts shared repo-local helpers for those contracts and uses them from the
existing validation and archive surfaces. The goal is to keep official OpenSpec lifecycle
semantics unchanged while making active-change and archive-state checks consistent.

______________________________________________________________________

## What Changes

In scope:

- Extract shared helpers for proposal capability metadata, proposal contract parsing,
  `tasks.md` status parsing, and archive outcome classification.
- Rewire `check_openspec_change_completeness`, `archive_openspec_change`, and
  OpenSpec routing helpers to consume the shared contracts.
- Tighten repo-local archive closeout so success requires canonical archive state rather
  than only a zero exit code from `openspec archive`.
- Record the refactor and lifecycle contract updates through normal OpenSpec
  proposal/design/spec/tasks artifacts.

Out of scope:

- Replacing official `openspec archive` or inventing a second lifecycle authority.
- Changing live capability ownership, dynamic facet taxonomy, or historical alias
  normalization rules.
- Pulling unrelated staged repository work into this commit.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: change=require synchronized active-change status metadata and
  verified archive postconditions for repo-local OpenSpec closeout
- `openspec-validation`: change=keep active proposal capability diagnostics consistent
  across repo-local validation and routing consumers

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_archive_layout.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_archive_layout.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_archive_outcome.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_archive_outcome.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change_routing.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change_routing.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_proposal_contract.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_proposal_contract.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_proposal_metadata.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_proposal_metadata.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_tasks_status.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_tasks_status.py)
  - [scripts/checks/check_openspec_change_completeness.py](../../../../scripts/checks/check_openspec_change_completeness.py)
  - [scripts/maintenance/archive_openspec_change.py](../../../../scripts/maintenance/archive_openspec_change.py)
  - [tests/unit/di_effect_tooling/test_openspec_change_routing.py](../../../../tests/unit/di_effect_tooling/test_openspec_change_routing.py)
  - [tests/unit/di_effect_tooling/test_openspec_proposal_contract.py](../../../../tests/unit/di_effect_tooling/test_openspec_proposal_contract.py)
  - [tests/unit/di_effect_tooling/test_openspec_proposal_metadata.py](../../../../tests/unit/di_effect_tooling/test_openspec_proposal_metadata.py)
  - [tests/unit/di_effect_tooling/test_openspec_tasks_status.py](../../../../tests/unit/di_effect_tooling/test_openspec_tasks_status.py)
  - [tests/unit/scripts/test_archive_openspec_change.py](../../../../tests/unit/scripts/test_archive_openspec_change.py)
  - [tests/unit/scripts/test_check_openspec_change_completeness.py](../../../../tests/unit/scripts/test_check_openspec_change_completeness.py)

- Interfaces, migrations, or operational risks:

  - Archive closeout will now fail when the active change still exists or archived
    `tasks.md` metadata is incomplete, so callers must treat zero-exit archive output as
    insufficient without repo-local postcondition verification.
