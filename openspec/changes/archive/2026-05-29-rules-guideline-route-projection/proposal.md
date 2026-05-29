# Proposal: Rules Guideline Route Projection

---

## Why

The previous guideline index projection removed one hand-maintained list, but
[`rules/guidelines.md`](../../../../rules/guidelines.md) still manually restates the same route and
role taxonomy owned by [agent guide contract policy][policy-agent-guide-contract]. That keeps a
second route surface alive in prose, so future guideline moves can pass taxonomy checks while
leaving the human entrypoint stale.

This change moves the remaining route and role metadata into the existing guide contract owner and
renders the entrypoint through bounded docs auto-blocks.

---

## What Changes

In scope:

- Add structured guideline route-step and role-row metadata to the existing agent guide contract.
- Render the [Development Guidelines](../../../../rules/guidelines.md) activation route and taxonomy
  through docs auto-blocks.
- Add focused tests for contract loading and auto-block rendering.
- Add an OpenSpec scenario that makes entrypoint route projection part of the agent-surface
  contract.

Out of scope:

- Creating a new rules registry, generator, skill, or OpenSpec capability.
- Rewriting the decision-page content under `rules/guidelines/`.
- Changing the existing guideline taxonomy categories or line limits.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=guideline-entrypoint-projection; reuse=extend; change=guideline
  entrypoint route and role tables render from the agent guide contract owner instead of
  hand-maintained Markdown; facet:surface=docs,schema,cli

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/agent_guide_contract.toml`
  - `.config/tooling/docs/governance.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/governance/agent_guide.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/automation/auto_blocks/render.py`
  - [Development Guidelines](../../../../rules/guidelines.md)
  - `tests/unit/di_effect_tooling/repo/test_agent_guide_contract_policy.py`
  - `tests/unit/di_effect_tooling/docs/automation/test_auto_blocks_render.py`

- Interfaces, migrations, or operational risks:

  - The human guideline entrypoint becomes generated inside bounded blocks; maintainers must edit
    the TOML owner first, then run `di-effect docs auto-blocks`.

[policy-agent-guide-contract]: ../../../../.config/tooling/repo/agent_guide_contract.toml
