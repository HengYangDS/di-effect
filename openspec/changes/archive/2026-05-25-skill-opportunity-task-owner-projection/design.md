# Design: Skill Opportunity Task Owner Projection

---

## Decision

Extend the existing `build_skill_task_projection` output shape without adding a parallel registry.

The projection keeps the source opportunity row as authority and derives only task-facing metadata:

- `owner_skill`: the skill that owns the follow-up decision.
- `recommended_action`: a conservative action boundary for the task.
- `sources`: copied from the opportunity row when present.
- `meta_skill_kind`: copied from the opportunity row when present.

Evidence-backed portfolio categories map to `di-effect-skill-portfolio-governance`:

- `evidence_meta_skill`
- `evidence_new_skill`
- `evidence_contract_gap`
- `portfolio_contract`

Any `candidate:*` skill string also maps to the portfolio owner because candidate labels are
evidence subjects, not governed skill owners.

---

## Rationale

This keeps the loop compact:

- `skill-scan` remains the evidence classifier.
- `skill-sync` remains the task projection surface.
- `skill_activation_contracts.toml` remains the routing and ownership SSOT.
- `di-effect-skill-portfolio-governance` remains the owner for deciding update/create/retire.

The change avoids the false implication that a candidate row is already a skill to create. It also
keeps source paths visible in downstream task records so local work can trace back to chronicle
evidence.

---

## Validation

- Focused task-projection test for meta-skill evidence owner routing.
- Existing opportunity command tests.
- `skill-scan --check` and `skill-proof --check --fail-on-findings`.
- OpenSpec validate/archive checks.
- Changed-scope policy.
