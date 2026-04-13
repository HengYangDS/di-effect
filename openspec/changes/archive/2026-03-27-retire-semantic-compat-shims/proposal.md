# Proposal: Retire semantic compatibility shims

______________________________________________________________________

## Why

The repository already replaced ambiguous internal module buckets with canonical names, but two
legacy import aliases remain as temporary compatibility surfaces:

- `di_effect_dataeng.csv_utils` -> `di_effect_dataeng.csv_io`
- `di_effect_perf.async_utils` -> `di_effect_perf.loop_resources`

Those shims are acceptable only as bounded migration bridges. Without an active change vehicle,
"temporary" becomes folklore: the alias keeps semantic legitimacy even after the canonical import is
clear.

The naming problem is therefore not just lexical. It is lifecycle drift. A compatibility surface
must be tied to the canonical thing it points at and to the tracked change that removes it.

______________________________________________________________________

## What Changes

In scope:

- Create an active OpenSpec change that owns retirement of the two remaining semantic compatibility
  shims by `2026-06-30` and remains open until both shims plus their policy rows are removed.
- Require every `compatibility_surface` entry in semantic identifier review policy to declare the
  active OpenSpec `change_slug` that owns its removal plus the explicit repo paths, if any, that may
  retain legacy imports during the migration window.
- Extend the semantic identifier review gate so compatibility-surface exceptions fail when the
  linked active change is missing, in addition to the existing candidate/import/notice/sunset
  checks.
- Extend the public import contract gate so deprecated compatibility import paths fail outside the
  semantic allowlist recorded on the compatibility-surface inventory.

Out of scope:

- Adding new compatibility shims.
- Preserving retired shim policy rows as historical exceptions after removal.
- Broad package API redesign beyond these two import aliases.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: change=bind semantic compatibility surfaces to canonical import identity plus an active retirement change slug.
- `proof-baseline`: change=require semantic identifier review to fail compatibility-surface exceptions that lose active change linkage or retirement evidence.

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [.config/tooling/repo/semantic_identifier_review.toml](../../../../.config/tooling/repo/semantic_identifier_review.toml)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/semantic_identifier_review_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/semantic_identifier_review_policy.py)
  - [scripts/checks/check_semantic_identifier_review.py](../../../../scripts/checks/check_semantic_identifier_review.py)
  - [scripts/checks/check_public_import_contracts.py](../../../../scripts/checks/check_public_import_contracts.py)
  - [tests/unit/di_effect_tooling/test_semantic_identifier_review_policy.py](../../../../tests/unit/di_effect_tooling/test_semantic_identifier_review_policy.py)
  - [tests/unit/scripts/test_check_semantic_identifier_review.py](../../../../tests/unit/scripts/test_check_semantic_identifier_review.py)
  - [tests/unit/scripts/test_check_public_import_contracts.py](../../../../tests/unit/scripts/test_check_public_import_contracts.py)
  - [scripts/README.md](../../../../scripts/README.md)

- Interfaces, migrations, or operational risks:

  - Compatibility-surface policy rows become invalid unless they point at a live retirement change.
  - The two retained shims stay explicitly temporary and remain removable on or before `2026-06-30`.
  - OpenSpec completeness stays owned by the existing OpenSpec gates rather than being duplicated in
    naming policy code.

______________________________________________________________________

## Affected Specs

- [openspec/specs/repo-ontology-governance/spec.md](../../../specs/repo-ontology-governance/spec.md)
- [openspec/specs/proof-baseline/spec.md](../../../specs/proof-baseline/spec.md)
