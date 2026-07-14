# Proposal: Stale Skill Activation Selector

---

## Why

The root `.node-version` selector was intentionally removed by the Node 26 runtime-contract change.
The skill activation policy still matched that deleted path, leaving a selector that cannot refer to
a tracked surface and can misstate the scope of future work.

---

## What Changes

In scope:

- Remove the obsolete `.node-version` activation glob from the existing repository-infrastructure
  skill contract.
- Add a regression proving the removed selector no longer activates a skill.

Out of scope:

- Changing Node runtime policy, CI selectors, or the retained repository-infrastructure skill.
- Creating a new skill or a replacement root version-selector file.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-activation-selector-accuracy; reuse=extend;
  change=activation routing must not retain globs for removed tracked selectors;
  facet:lifecycle=activation; facet:surface=skills; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/skill_activation_contracts.toml`
  - `tests/unit/di_effect_tooling/repo/runtime/skill_activation/test_payload.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Operational risk: requests that name the removed path become unmatched rather than incorrectly
  activating repository-infrastructure governance.
