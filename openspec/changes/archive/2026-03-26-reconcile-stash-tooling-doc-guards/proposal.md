# Proposal: Reconcile Residual Stash Tooling and Docs Guards

______________________________________________________________________

## Why

Residual stash recovery still contains a narrow set of documentation and tooling guard
improvements that never landed cleanly on `dev`. The repository has already moved ahead
on most package owners, so replaying the stash verbatim would mix recovered guard logic
with stale implementations and create regressions.

This change narrows the reconciliation to the surviving behavior that is still missing
from the tree: repo-neutral documentation navigation, stricter documentation-entrypoint
validation, shared validation-helper reuse, and launcher-aware tool-stack reporting.

______________________________________________________________________

## What Changes

In scope:

- Recover documentation guard updates for import examples, path guidance, and doc-check
  planning.
- Recover repo-neutral runbook and CLI inventory rendering so tracked source paths stay
  Markdown-linked and host-neutral.
- Recover launcher/profile validation in the tool stack registry plus the matching
  quality-inventory reporting surfaces.
- Align changed-only Python 3.6 compatibility scans with the shared diff-base resolver
  used by other repository validation entrypoints.
- Record the narrowed recovery set through normal OpenSpec proposal/design/spec/tasks
  artifacts.

Out of scope:

- Replaying stale stash content for unrelated examples, handoff artifacts, or package
  implementations that already evolved on `dev`.
- Reverting current package owners to an older stash snapshot.
- Using this recovery change as the vehicle for broader package- or tooling-level
  architecture redesign.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: recover repository validation behavior for doc entrypoints,
  repo-neutral navigation inventories, launcher-aware tooling inventories, and shared
  changed-only diff resolution; facet:surface=docs,cli,tooling;
  facet:lifecycle=validation,recovery

______________________________________________________________________

## Impact

- Affected code/tests:

  - [docs/guides/reference/runbook-registry.md](../../../../docs/guides/reference/runbook-registry.md)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/registry.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/registry.py)
  - [scripts/checks/check_doc_imports.py](../../../../scripts/checks/check_doc_imports.py)
  - [scripts/checks/check_doc_path_guidance.py](../../../../scripts/checks/check_doc_path_guidance.py)
  - [scripts/checks/check_py36_compat.py](../../../../scripts/checks/check_py36_compat.py)
  - [scripts/generate/generate_quality_tool_inventory.py](../../../../scripts/generate/generate_quality_tool_inventory.py)
  - [scripts/run/doc_checks_plan.py](../../../../scripts/run/doc_checks_plan.py)
  - [scripts/sync/sync_cli_inventory.py](../../../../scripts/sync/sync_cli_inventory.py)
  - [tests/unit/di_effect_tooling/tool_stack/test_registry.py](../../../../tests/unit/di_effect_tooling/tool_stack/test_registry.py)
  - [tests/unit/scripts/test_check_doc_imports.py](../../../../tests/unit/scripts/test_check_doc_imports.py)
  - [tests/unit/scripts/test_check_doc_path_guidance.py](../../../../tests/unit/scripts/test_check_doc_path_guidance.py)
  - [tests/unit/scripts/test_check_py36_compat.py](../../../../tests/unit/scripts/test_check_py36_compat.py)
  - [tests/unit/scripts/test_generate_quality_tool_inventory.py](../../../../tests/unit/scripts/test_generate_quality_tool_inventory.py)
  - [tests/unit/scripts/test_sync_cli_inventory.py](../../../../tests/unit/scripts/test_sync_cli_inventory.py)

- Interfaces, migrations, or operational risks:

  - Recovery must land only the still-valid guard logic from stash and must not
    overwrite newer package implementations with older snapshots.
