# Proposal: Retire remaining live semantic naming debt

______________________________________________________________________

## Intent

Retire the last live semantic naming exceptions so governed current truth no longer depends on
path-scoped waivers, and align DocOS registry sync defaults with the canonical filesystem source
already used by active automation.

______________________________________________________________________

## Scope

In scope:

- rename the remaining live exception-backed SSOT documents under blueprint and ADR audit report
  surfaces to semantically faithful canonical paths;
- preserve existing Doc IDs while updating registry titles, redirects, and active references;
- remove the now-empty semantic naming exception inventory from the tracked policy surface;
- teach retired-path normalization tooling about this final live-debt wave; and
- change `scripts.docs.generate_ssot_views` to default to `filesystem` source, plus update active
  runbook commands to use the explicit canonical form.

Out of scope:

- rewriting archive-only historical proposals that intentionally preserve their original command or
  filename evidence;
- changing numbered series families or forbidden token inventories; and
- repo-wide rename work outside the remaining live exception paths.

______________________________________________________________________

## Approach

Finish the treatment side of semantic naming governance by eliminating the last live waivers and
making current-truth regeneration default to the same filesystem authority already used by rollout
automation.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: change=retire remaining live naming waivers and make current-truth registry
  sync default to the canonical filesystem source; facet:surface=docs,scripts,tests,openspec

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [docs/operations/blueprint/bp-016-acceptance-closeout-and-baseline-freeze.md](../../../../docs/operations/blueprint/bp-016-acceptance-closeout-and-baseline-freeze.md)
  - [docs/adr/reports/adr-audit-report.md](../../../../docs/adr/reports/adr-audit-report.md)
  - [docs/adr/reports/adr-audit-report/aar-021-target-architecture.md](../../../../docs/adr/reports/adr-audit-report/aar-021-target-architecture.md)
  - [docs/adr/reports/adr-audit-report/aar-028-post-029-adr-snapshot.md](../../../../docs/adr/reports/adr-audit-report/aar-028-post-029-adr-snapshot.md)
  - [docs/adr/reports/adr-audit-report/aar-029-adr-set-shape-snapshot.md](../../../../docs/adr/reports/adr-audit-report/aar-029-adr-set-shape-snapshot.md)
  - [.config/tooling/repo/semantic_naming.toml](../../../../.config/tooling/repo/semantic_naming.toml)
  - [scripts/maintenance/normalize_research_legacy_links.py](../../../../scripts/maintenance/normalize_research_legacy_links.py)
  - [scripts/docs/generate_ssot_views.py](../../../../scripts/docs/generate_ssot_views.py)
  - [docs/guides/reference/runbook-registry-governance-rollout-closure.md](../../../../docs/guides/reference/runbook-registry-governance-rollout-closure.md)
  - [tests/unit/di_effect_tooling/test_semantic_naming_policy.py](../../../../tests/unit/di_effect_tooling/test_semantic_naming_policy.py)
  - [tests/unit/scripts/test_generate_ssot_views.py](../../../../tests/unit/scripts/test_generate_ssot_views.py)
  - [tests/unit/scripts/test_normalize_research_legacy_links.py](../../../../tests/unit/scripts/test_normalize_research_legacy_links.py)

- Interfaces, migrations, or operational risks:

  - Direct references must converge with redirects and DocOS regeneration in the same wave so Doc
    IDs do not drift.
  - Operators invoking `generate_ssot_views` without `--source` will now get filesystem mode by
    default, which matches active rollout automation and eliminates the stale `registry-md`
    fallback from default behavior.

______________________________________________________________________

## Affected Specs

- [openspec/specs/document-lifecycle/spec.md](../../../specs/document-lifecycle/spec.md)
