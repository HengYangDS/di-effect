# Delta for repo-ontology-governance

______________________________________________________________________

## ADDED Requirements

### Requirement: Semantic Compatibility Surfaces Bind To Canonical Imports And Active Retirement Changes

The repository MUST treat semantic compatibility-surface modules as temporary alias surfaces bound
to a canonical import, bounded sunset, public migration notice, active OpenSpec retirement change,
and explicit legacy-import allowlist rather than as open-ended naming exceptions.

#### Scenario: compatibility-surface policy row declares lifecycle metadata

- GIVEN a semantic identifier review policy row with `decision = "compatibility_surface"`
- WHEN repository policy loads that row
- THEN the row MUST declare `candidate`, `canonical_import`, `owner`, `sunset`, `notice_path`, `change_slug`, and `allowed_legacy_import_paths`
- AND `change_slug` MUST resolve to an active change directory under `openspec/changes/<slug>/`

#### Scenario: shim retirement removes the exception instead of freezing legacy precedent

- GIVEN maintainers remove a compatibility-surface module after downstream migration completes
- WHEN they retire the linked shim and close the linked change
- THEN the compatibility-surface policy row MUST be removed
- AND the canonical import MUST remain the only live semantic owner
