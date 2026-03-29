---
id: CHG-20260304-skill-opportunity-discovery-pressure-causality-fusion
status: accepted
owner: unassigned
date: 2026-03-04
summary: Expanded skill opportunity discovery signal coverage to reduce blind spots:.
links:
  spec:
  decision:
ssot_refs: []
---

# Skill Opportunity Discovery Pressure + Causality Fusion

---

## Summary

- Expanded skill opportunity discovery signal coverage to reduce blind spots:

  - Added sync execution pressure signals from `opportunity_tasks` reports/history:

    - `sync_pressure_hits` from `not_promotion_ready`, `not_reopen_eligible`,
      `canary_create_limited`, `max_actions_reached`.

    - `sync_failed_hits` from failed sync actions.
    - `sync_noise_hits` from low-signal skip reasons.

  - Added causality feedback signals from unattended evidence
    (`skill-opportunity-causality.json`):

    - `causality_diverged_hits` from inferred `relation=diverged`.
    - `causality_aligned_hits` from inferred `relation=aligned`.
    - `causality_shift_hits` from non-stable ranking deltas.

- Integrated the new signals into ranking, confidence, novelty, and ROI estimation:

  - Added scoring weights `sync_pressure_weight` and
    `causality_divergence_weight`.

  - Added sync pressure bonus, sync noise penalty, causality divergence/shift
    bonuses, and causality alignment moderation.

  - Extended rationale and report signal payload with new fields.

- Extended discovery report structure with explicit diagnostics:

  - `sync_pressure` section (per-domain + totals).
  - `causality_feedback` section (per-domain + totals).

- Updated operator references so unattended workflows explicitly include the new
  feedback loops.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/discover_skill_opportunities.py](../../../../scripts/maintenance/discover_skill_opportunities.py)
- [tests/unit/scripts/test_discover_skill_opportunities.py](../../../../tests/unit/scripts/test_discover_skill_opportunities.py)
- [scripts/README.md](../../../../scripts/README.md)
- [skills/di-effect-skill-evolution-ops/SKILL.md](../../../../skills/di-effect-skill-evolution-ops/SKILL.md)
- [skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md](../../../../skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md)

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

```bash
python -m pytest -q --no-cov \
  tests/unit/scripts/test_discover_skill_opportunities.py

python scripts/maintenance/discover_skill_opportunities.py \
  --window-days 30 \
  --top 12

python scripts/maintenance/autonomous_evolve.py \
  --profile daily \
  --skip-policy \
  --skip-tests \
  --skip-docs \
  --evidence-tag smoke-causality-20260304 \
  --stop-on-failure
```

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
