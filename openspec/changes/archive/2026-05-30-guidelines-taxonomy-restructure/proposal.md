# Proposal: Guidelines Taxonomy Restructure

---

## Why

The rules guideline taxonomy is already machine-owned, but its physical layout still carries the old
flat files and `appendices/` vocabulary. That creates a split between the declared
Entry/Index/Decision/Reference/Metadata taxonomy and the repository shape agents actually load.

The fix should make the taxonomy visible in the filesystem and enforce it through the existing agent
guide contract check.

---

## What Changes

In scope:

- Move guideline decision pages under `rules/guidelines/decision/`, reference pages under
  `rules/guidelines/reference/`, and metadata authoring guidance under `rules/guidelines/metadata/`.
- Rename active guideline files to kebab-case path segments.
- Replace the old guideline `appendices` auto-block with a `reference` auto-block.
- Add guide-contract enforcement for physical taxonomy drift and legacy underscore paths.

Out of scope:

- Preserving old guideline paths through compatibility files.
- Rewriting unrelated documentation families that still use a domain-specific appendix concept.
- Changing Tao, ADR, or package architecture facts.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=guideline-taxonomy; reuse=extend; change=guideline physical
  layout mirrors the taxonomy owner and rejects legacy appendix/underscore active surfaces;
  facet:surface=docs

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/agent_guide_contract.toml`
  - `.config/tooling/docs/governance.toml`
  - [rules/guidelines.md](../../../rules/guidelines.md)
  - `rules/guidelines/**`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/guide.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/automation/auto_blocks/render.py`
  - focused guide-contract and auto-block tests

- Interfaces, migrations, or operational risks:

  - Active guideline deep links move from flat underscore names to taxonomy-owned kebab-case paths.
  - No forwarding Markdown files are added; callers must use the new taxonomy paths.
