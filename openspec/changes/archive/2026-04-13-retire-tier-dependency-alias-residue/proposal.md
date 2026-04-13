# Proposal: Retire Tier Dependency Alias Residue

______________________________________________________________________

## Why

The canonical package-boundary truth already lives in the assembly dependency contract policy and
its single gate entrypoint. The remaining tier-dependency alias module, alias script, and duplicated
operator wording preserve a second vocabulary for the same invariant, which keeps dead compatibility
surface alive and weakens SSOT, DRY, and MECE.

This change is needed now because the current `dev` branch already absorbed the canonical package
topology contract work. The remaining residue has no in-tree consumers, so keeping it only prolongs
ambiguity and stale lint/doc burden.

______________________________________________________________________

## What Changes

In scope:

- Remove the repo-local tier-dependency alias module and alias gate entrypoint.
- Delete duplicate compatibility test residue and stale lint-baseline rows tied to removed files.
- Update active docs and release notes to use canonical assembly dependency terminology only.
- Record the tightened invariant under the existing `package-isolation` capability.

Out of scope:

- Rewriting archived OpenSpec history or historical archive folders.
- Renaming the `SSOT-15` gate identifier.
- Changing the semantics of the canonical assembly dependency contract policy itself.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `package-isolation`: change=retire tier-dependency compatibility aliases so package boundary
  validation uses the canonical assembly dependency contract interface only;
  subject=assembly-dependency-contracts; reuse=reuse; facet:authority=repo-local;
  facet:lifecycle=validation; facet:surface=schema,docs

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/tier_dependencies_policy.py`
  - `scripts/checks/check_tier_dependencies.py`
  - `tests/unit/scripts/test_check_tier_dependencies.py`
  - `rules/lint/baselines/ruff-strict-baseline.json`
  - `docs/operations/notice.md`
  - `docs/operations/release/CHANGELOG.md`
  - `docs/planning/ecosystem/eco-002-ssot-alignment-checklist.md`
  - `docs/planning/ecosystem/eco-003-closed-loop-checklist.md`
  - `docs/planning/ecosystem/ecosystem-plan/eco-020-next-actions.md`

- Interfaces, migrations, or operational risks:

  - Any out-of-tree caller that still imports the alias module or runs the alias script MUST switch
    to the canonical assembly dependency contract surfaces.
  - No in-tree migration is expected because no tracked code paths still depend on the alias layer.
