# Proposal: Guideline Route Test Contract

---

## Why

The guideline route contract now requires route targets to resolve to declared decision or reference
material. The implementation and live policy already follow that rule, but one unit test still
asserted the retired appendices index route. Hosted portability jobs correctly exposed the stale
assertion across Python 3.12, 3.13, and 3.14.

---

## What Changes

In scope:

- Align the agent guide contract unit test with the canonical guideline route target:
  [Full Decision Matrix Reference][guide-full-decision-matrix-reference].
- Make the live spec explicit that contract proof assertions must use the same taxonomy-owned route
  target as the policy loader.

Out of scope:

- No change to guideline taxonomy ownership.
- No route back to index or entrypoint files.
- No Python support-range change.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-guideline-route-proof; reuse=extend; change=align
  contract proof expectations with the taxonomy-owned guideline route target; facet:surface=docs

---

## Impact

- Affected code/tests:

  - `tests/unit/di_effect_tooling/repo/test_agent_guide_contract_policy.py`

- Interfaces, migrations, or operational risks:

  - Hosted Python portability jobs should stop failing on the stale guideline route assertion.

[guide-full-decision-matrix-reference]: ../../../../rules/guidelines/appendices/full_decision_matrix_reference.md
