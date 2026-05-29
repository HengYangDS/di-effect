# Proposal: Agent Guide Reading Projection

---

## Why

`rules/agents/agents.md` still hand-maintains two closed lookup lists: authority order and required
reading. The same facts already belong to `.config/tooling/repo/agent_guide_contract.toml`, which
also drives guide checks and other rules projections.

This change removes the remaining duplicate hand-maintained lists by projecting them through the
existing docs auto-block system. Authored operating prose stays in the agent guide; only closed,
machine-checkable rows move to the contract owner.

---

## What Changes

In scope:

- Model agent-guide authority and required-reading rows in the existing guide contract policy.
- Render the two agent-guide sections as bounded docs auto-blocks.
- Update focused tests for policy loading and auto-block rendering.
- Record the projection requirement in `agent-surface-contracts`.

Out of scope:

- Creating a new rules registry, generator, or policy engine.
- Rewriting the agent operating kernel or skill activation semantics.
- Moving explanatory agent guidance prose out of Markdown.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-guide-reading-taxonomies; reuse=extend; change=agent
  guide authority and required-reading lists project from the existing guide contract owner;
  facet:lifecycle=authoring,validation; facet:surface=docs,schema; facet:consumer=agent,hybrid;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/agent_guide_contract.toml`
  - `.config/tooling/docs/governance.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/automation/auto_blocks/render.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/governance/agent_guide.py`
  - `rules/agents/agents.md`
  - `tests/unit/di_effect_tooling/docs/automation/test_auto_blocks_render.py`
  - `tests/unit/di_effect_tooling/repo/test_agent_guide_contract_policy.py`

- Interfaces, migrations, or operational risks:

  - `di-effect docs auto-blocks --check` becomes the drift gate for the projected agent-guide
    reading blocks.
  - `di-effect control-plane check guide` remains the guide contract validation boundary.
