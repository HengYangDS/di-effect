# Proposal: Retire wave 1 semantic naming debt in blueprint and ecosystem SSOT

______________________________________________________________________

## Intent

Retire the first high-value batch of historical naming debt so live SSOT paths describe the stable
subject they govern instead of rhetorical posture or temporal status wording.

______________________________________________________________________

## Scope

In scope:

- rename four live SSOT documents to semantically faithful canonical paths;
- preserve the existing Doc IDs for those documents while updating registry titles and paths;
- publish compatibility redirects and rewrite active direct references to the new canonical paths;
- retire the corresponding semantic naming exception entries in the same change; and
- teach rename-normalization tooling and tests about the retired paths so future rewrites converge
  automatically.

Out of scope:

- a repo-wide rename sweep across frozen archives and historical evidence bundles;
- changing unrelated document bodies whose current paths are already semantically faithful; and
- adding new forbidden token families or widening the semantic naming policy itself.

______________________________________________________________________

## Approach

Treat semantic debt retirement as an atomic migration unit. A live document rename is only complete
when the filesystem path, document title, registry, generated DocOS views, compatibility redirects,
active references, and exact exception inventory all converge in one wave.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: change=require semantic naming retirement waves to preserve Doc IDs,
  publish compatibility redirects, regenerate current truth, and remove retired waivers in the same
  change; facet:surface=docs,scripts,tests,openspec

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [docs/operations/blueprint/bp-001-repository-mechanism-landscape.md](../../../../docs/operations/blueprint/bp-001-repository-mechanism-landscape.md)
  - [docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md](../../../../docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md)
  - [docs/planning/ecosystem/eco-004-architecture-map-and-progress-ledger.md](../../../../docs/planning/ecosystem/eco-004-architecture-map-and-progress-ledger.md)
  - [docs/planning/ecosystem/ecosystem-plan/design-ssot-alignment.md](../../../../docs/planning/ecosystem/ecosystem-plan/design-ssot-alignment.md)
  - [docs/\_meta/registry.toml](../../../../docs/_meta/registry.toml)
  - [docs/\_meta/redirects.toml](../../../../docs/_meta/redirects.toml)
  - [scripts/maintenance/normalize_research_legacy_links.py](../../../../scripts/maintenance/normalize_research_legacy_links.py)
  - [scripts/checks/check_opaque_stage_markers.py](../../../../scripts/checks/check_opaque_stage_markers.py)
  - [tests/unit/di_effect_tooling/test_semantic_naming_policy.py](../../../../tests/unit/di_effect_tooling/test_semantic_naming_policy.py)
  - [tests/unit/scripts/test_normalize_research_legacy_links.py](../../../../tests/unit/scripts/test_normalize_research_legacy_links.py)

- Interfaces, migrations, or operational risks:

  - Direct links remain valid only if active references are rewritten; redirects are compatibility,
    not a substitute for current-truth updates.
  - Registry path changes must land before DocOS generation so existing Doc IDs do not drift.
  - Retired exception entries now disappear immediately, which makes any missed old reference fail
    fast in validation instead of silently persisting.

______________________________________________________________________

## Affected Specs

- [openspec/specs/document-lifecycle/spec.md](../../../specs/document-lifecycle/spec.md)
