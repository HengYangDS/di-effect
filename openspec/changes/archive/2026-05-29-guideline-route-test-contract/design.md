# Design: Guideline Route Test Contract

---

## Context

The prior governance surface convergence change moved guideline Lookup routing away from
[Appendices][guide-appendices-index] and into
[Full Decision Matrix Reference][guide-full-decision-matrix-reference]. That matches the rule that
route targets must point to decision or reference material, not index surfaces.

---

## Goals / Non-Goals

**Goals:**

- Keep the test suite aligned with the taxonomy owner in
  `.config/tooling/repo/agent_guide_contract.toml`.
- Preserve the decision/reference route invariant that prevents index files from owning route
  decisions.

**Non-Goals:**

- Do not change the guideline route taxonomy.
- Do not loosen the route checker.
- Do not alter Python runtime support.

---

## Decision

Update the unit test to assert the taxonomy-owned Lookup route:
[Full Decision Matrix Reference][guide-full-decision-matrix-reference].

The spec delta only clarifies proof alignment. The behavioral rule already exists: route targets
must be classified decision or reference material, and index surfaces must not own a decision route.

---

## Validation Strategy

- Focused unit test:
  `python -m pytest tests/unit/di_effect_tooling/repo/test_agent_guide_contract_policy.py --no-cov`
- Changed-scope policy after the OpenSpec delta is present.
- Official OpenSpec validation before archive.

[guide-appendices-index]: ../../../../rules/guidelines/appendices/README.md
[guide-full-decision-matrix-reference]: ../../../../rules/guidelines/appendices/full_decision_matrix_reference.md
