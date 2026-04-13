# Proposal: Doc Naming Governance

## Why

The repository's document naming policy had one unresolved live debt even after exception inventory
tightening: the ADR and DEC active decision roots still used the temporal directory name `current/`
even though those collections were governed as accepted, binding decisions. That made the
highest-authority decision surface violate the same semantic naming rules the repository was trying
to enforce elsewhere. In parallel, exception inventories could drift away from live docs or repo
files, and exception expiry only failed after the deadline instead of before it. Together those gaps
left hidden policy debt in place and made repo-wide enforcement inconsistent with the tracked naming
policy.

______________________________________________________________________

## What Changes

- Add governance-level review-window enforcement to the tracked semantic naming policy so every
  exception must be renewed or retired before expiry.
- Keep ordered directory exceptions empty by default and fail when configured docs convention files,
  ordered dirs, exempt dirs, repo convention files, or root-allowed Markdown paths no longer resolve
  to live surfaces.
- Make the repo-wide Markdown filename casing lane consume the same tracked allowlists as the
  governed docs naming lane, including repo-root convention basenames such as `LICENSE`.
- Retire the live `docs/adr/current/` and `docs/dec/accepted/` directory debt by renaming the active
  decision collections to `accepted/`, updating active consumers, and publishing compatibility
  redirects.
- Preserve DocOS document identity during approved path renames so registry synchronization reuses
  existing `doc_id` values instead of treating a canonical move as a new document.
- Extend regression coverage for policy loading, stale inventory failure modes, redirect-backed
  identity preservation, and active decision-path migration.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: primary invariant=document naming rules, exception scope, and casing
  allowlists stay synchronized with live governed surfaces; change=tracked doc naming exceptions
  enter a hard review window before expiry, stale docs or repo-wide allowlist inventory now fails
  the naming gates, ADR and DEC live roots move from `current/` to `accepted/`, and redirect-backed
  registry sync preserves `doc_id` during canonical path migration;
  facet:lifecycle=authoring,validation,migration; facet:surface=docs,schema,cli;
  facet:consumer=human,hybrid; facet:authority=repo-local

______________________________________________________________________

## Out of Scope

- Renaming unrelated governed documents or widening semantic naming rules beyond the reviewed
  ADR/DEC active decision collections.
- Resetting local YouTrack state or changing unrelated repo-wide format-selection debt.
- Archiving this change or updating unrelated capability specs outside the normal closeout flow.

______________________________________________________________________

## Impact

- [.config/tooling/repo/semantic_naming.toml](../../../../.config/tooling/repo/semantic_naming.toml)
- [.config/tooling/repo/meta/asset_kinds.toml](../../../../.config/tooling/repo/meta/asset_kinds.toml)
- [.config/tooling/repo/meta/projection_contracts.toml](../../../../.config/tooling/repo/meta/projection_contracts.toml)
- [.config/tooling/repo/meta/surface_roles.toml](../../../../.config/tooling/repo/meta/surface_roles.toml)
- [docs/\_meta/redirects.toml](../../../../docs/_meta/redirects.toml)
- [docs/adr/](../../../../docs/adr)
- [docs/dec/](../../../../docs/dec)
- [docs/operations/registry-guide.md](../../../../docs/operations/registry-guide.md)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/semantic_naming_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/semantic_naming_policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_archive_layout.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_archive_layout.py)
- [scripts/checks/check_active_doc_spec_links.py](../../../../scripts/checks/check_active_doc_spec_links.py)
- [scripts/checks/check_non_semantic_naming.py](../../../../scripts/checks/check_non_semantic_naming.py)
- [scripts/docs/generate_ssot_views.py](../../../../scripts/docs/generate_ssot_views.py)
- [tests/unit/di_effect_tooling/test_semantic_naming_policy.py](../../../../tests/unit/di_effect_tooling/test_semantic_naming_policy.py)
- [tests/unit/di_effect_tooling/test_docs_paths.py](../../../../tests/unit/di_effect_tooling/test_docs_paths.py)
- [tests/unit/di_effect_tooling/test_openspec_archive_layout.py](../../../../tests/unit/di_effect_tooling/test_openspec_archive_layout.py)
- [tests/unit/scripts/test_check_active_doc_spec_links.py](../../../../tests/unit/scripts/test_check_active_doc_spec_links.py)
- [tests/unit/scripts/test_check_non_semantic_naming.py](../../../../tests/unit/scripts/test_check_non_semantic_naming.py)
- [tests/unit/scripts/test_generate_ssot_views.py](../../../../tests/unit/scripts/test_generate_ssot_views.py)
- `tests/unit/scripts/test_run_policy.py`
- [openspec/specs/document-lifecycle/spec.md](../../../specs/document-lifecycle/spec.md)
