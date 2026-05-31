# Change: Agent Rules Taxonomy Restructure

## Why

`rules/guidelines` now has a machine-owned taxonomy and physical layout guard, but `rules/agents/`
still keeps entrypoint, protocol, and directive documents flat in one directory. That shape makes
authority classes visible only through prose and link discipline, so future agent rule changes can
reintroduce parallel surfaces without a structural stop condition.

## What Changes

- Keep `rules/agents/agents.md` as the stable agent entrypoint.
- Move supporting agent rule documents into semantic physical categories:

  - protocol rules under `rules/agents/protocol/`
  - directive rules under `rules/agents/directives/`

- Add an `agent_rules_taxonomy` owner to `.config/tooling/repo/agent_guide_contract.toml`.
- Extend `di-effect control-plane check guide` so live `rules/agents/**.md` documents must be
  classified by that taxonomy and stored under the matching physical category.
- Project the taxonomy into `rules/agents/agents.md` through a docs auto-block instead of prose.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-rules-taxonomy; reuse=extend; change=agent rule support
  surfaces move from flat path prose to a guide-contract-owned physical taxonomy; facet:surface=docs
- `proof-lane-execution`: subject=agent-backend-proof-routing; reuse=extend; change=backend-neutral
  workflow proof routing follows the moved agent protocol rule path; facet:surface=docs

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/agent_guide_contract.toml`
  - `.config/tooling/docs/governance.toml`
  - `rules/agents/**`
  - `AGENTS.md`
  - `docs/_meta/**`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/**`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/automation/auto_blocks/render.py`
  - directive governance helpers that point at the active directive Markdown surface
  - focused tests for guide contract, auto-blocks, and directive projections

- Affected specs:

  - `openspec/specs/agent-surface-contracts/spec.md`
  - `openspec/specs/proof-lane-execution/spec.md`

- Risks:

  - Link drift from moved paths.
  - Host entrypoints or directive checks may still point at the old flat directive path.
  - Generated DocOS metadata must be regenerated rather than hand-edited.
