# Proposal: Semantic Owner Key Review

---

## Why

Full pre-push policy rejected the agent harness surface-map checker because the structured JSON key
`normative_owner` carried the governed `_owner` suffix without semantic review. The field does not
name a person, team, or ownership registry entry; it points to the normative OpenSpec authority for
the map.

## What Changes

In scope:

- Rename the agent harness surface-map authority key to `normative_authority_ref`.
- Update the checker and focused test fixture to use the same authority-reference key.
- Preserve the semantic identifier review policy by avoiding a new `_owner` exception.

Out of scope:

- Changing agent harness surface-map coverage or Tao-layer classification.
- Adding a broad semantic identifier review allowlist for authority-map keys.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-surface-map; reuse=extend; change=authority-map
  fields must name normative authority references without `_owner` suffix drift;
  facet:lifecycle=validation; facet:surface=schema

## Impact

- Affected code/tests:

  - `docs/_meta/agent_harness_surface_map.json`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/surface_map.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness.py`

- Validation:

  - Focused agent harness tests.
  - Semantic identifier review.
  - OpenSpec strict validation and spec-delta checks.
  - Fast-cached policy.
