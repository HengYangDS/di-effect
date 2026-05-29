# Proposal: Rules Root Taxonomy Projection

---

## Why

The rules root still hand-maintains several closed lookup surfaces that already belong to the agent
guide contract policy: authority order, kernel fields, coverage axes, header grammar, placement
taxonomy, and entrypoints. That keeps the human-facing rules page readable, but it leaves the exact
closed taxonomy split between Markdown and TOML.

This change compacts those closed rows into the existing contract owner and renders the Markdown as
bounded projections. Authored rule prose remains in Markdown; only mechanically checkable taxonomy
moves to the policy owner.

---

## What Changes

In scope:

- Add structured rules-root row metadata to `.config/tooling/repo/agent_guide_contract.toml`.
- Extend the existing docs auto-block renderer to project rules-root tables from that policy.
- Replace closed hand-written tables and lists in `rules/README.md` with bounded auto-blocks.
- Add focused tests and OpenSpec coverage for drift detection.

Out of scope:

- Creating a new rules registry, generator, or policy language.
- Moving explanatory first-principles prose out of `rules/README.md`.
- Reworking guideline split-content pages beyond the rules-root taxonomy projection.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=rules-root-taxonomies; reuse=extend; change=rules-root closed
  taxonomies project from the existing agent guide contract owner;
  facet:lifecycle=authoring,validation; facet:surface=docs,schema; facet:consumer=agent,hybrid;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/agent_guide_contract.toml`
  - `.config/tooling/docs/governance.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/automation/auto_blocks/render.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/governance/agent_guide.py`
  - `rules/README.md`
  - `tests/unit/di_effect_tooling/docs/automation/test_auto_blocks_render.py`
  - `tests/unit/di_effect_tooling/repo/test_agent_guide_contract_policy.py`

- Interfaces, migrations, or operational risks:

  - `di-effect docs auto-blocks --check` becomes the drift gate for the projected rules-root
    taxonomy blocks.
  - `di-effect control-plane check guide` remains the guide contract validation boundary.
