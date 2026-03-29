---
id: CHG-20260304-skill-weight-tuner-sync-feedback-coupling
status: accepted
owner: unassigned
date: 2026-03-04
summary: Added closed-loop coupling from task-sync execution back into opportunity-weight tuning.
links:
  spec:
  decision:
ssot_refs: []
---

# Skill Weight Tuner Sync Feedback Coupling

---

## Summary

- Added closed-loop coupling from task-sync execution back into opportunity-weight tuning.
- `tune_skill_opportunity_weights.py` now ingests:

  - latest `opportunity_tasks.json`
  - history snapshots `history/opportunity_tasks_*.json`

- Added sync feedback metrics aggregation:

  - per-domain `positives`, `negatives`, `low_signal_skips`, `neutral_skips`
  - derived `quality` and `stability`
  - global feedback summary in tuning payload.

- Updated tuning logic to apply feedback-aware adjustments:

  - global weight nudges for negative/unstable or high-quality stable feedback.
  - domain multiplier blending with feedback-derived multiplier (sample-gated).

- Extended output payload with `sync_feedback_metrics` and feedback input paths to make learning
  traceable.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/tune_skill_opportunity_weights.py](../../../../scripts/maintenance/tune_skill_opportunity_weights.py)
- [tests/unit/scripts/test_tune_skill_opportunity_weights.py](../../../../tests/unit/scripts/test_tune_skill_opportunity_weights.py)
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
python -m ruff check \
  scripts/maintenance/tune_skill_opportunity_weights.py \
  tests/unit/scripts/test_tune_skill_opportunity_weights.py

python -m pytest -q --no-cov \
  tests/unit/scripts/test_tune_skill_opportunity_weights.py \
  tests/unit/scripts/test_discover_skill_opportunities.py \
  tests/unit/scripts/test_tune_skill_sync_policy.py \
  tests/unit/scripts/test_sync_skill_evolution_tasks.py \
  tests/unit/scripts/test_autonomous_evolve.py

python -m scripts.maintenance.tune_skill_opportunity_weights \
  --profile unattended \
  --output-json var/artifacts/skills/opportunity_weights.json

python -m scripts.maintenance.discover_skill_opportunities \
  --output-json var/artifacts/skills/opportunities.json \
  --output-markdown var/artifacts/skills/opportunities.md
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
