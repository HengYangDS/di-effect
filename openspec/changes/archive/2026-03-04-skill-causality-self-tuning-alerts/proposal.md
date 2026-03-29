---
id: CHG-20260304-skill-causality-self-tuning-alerts
status: accepted
owner: unassigned
date: 2026-03-04
summary: Extended `tune_skill_opportunity_weights.py` with causality-feedback ingestion:.
links:
  spec:
  decision:
ssot_refs: []
---

# Skill Causality Self-Tuning + Alerting

---

## Summary

- Extended `tune_skill_opportunity_weights.py` with causality-feedback ingestion:

  - Added `--causality-report-glob` input (default:
    `var/evidence/*/skill-opportunity-causality.json`).

  - Added `causality_feedback_metrics` in tuner output payload.
  - Added causality-aware global adjustments:

    - `causality_high_divergence`
    - `causality_high_shift`
    - `causality_high_alignment`

  - Added causality-aware domain multiplier blending via
    `_domain_causality_multiplier`.

  - Added new scoring fields with drift-guard support:

    - `sync_pressure_weight`
    - `causality_divergence_weight`

- Extended `autonomous_evolve.py` causality report:

  - Included new scoring fields in weight delta analysis.
  - Added historical persistent-drift detection:

    - `divergence_alerts`
    - `auto_denoise_recommendations`

  - Added counts for divergence alerts in report metrics.

- Added tests for:

  - causality metric aggregation and tuning behavior
  - autonomous causality divergence alert generation

- Updated operational references in:

  - [scripts/README.md](../../../../scripts/README.md)
  - [skills/di-effect-skill-evolution-ops/SKILL.md](../../../../skills/di-effect-skill-evolution-ops/SKILL.md)
  - [skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md](../../../../skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md)

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/tune_skill_opportunity_weights.py](../../../../scripts/maintenance/tune_skill_opportunity_weights.py)
- [scripts/maintenance/autonomous_evolve.py](../../../../scripts/maintenance/autonomous_evolve.py)
- [tests/unit/scripts/test_tune_skill_opportunity_weights.py](../../../../tests/unit/scripts/test_tune_skill_opportunity_weights.py)
- [tests/unit/scripts/test_autonomous_evolve.py](../../../../tests/unit/scripts/test_autonomous_evolve.py)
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
  scripts/maintenance/autonomous_evolve.py \
  tests/unit/scripts/test_tune_skill_opportunity_weights.py \
  tests/unit/scripts/test_autonomous_evolve.py

python -m pytest -q --no-cov \
  tests/unit/scripts/test_tune_skill_opportunity_weights.py \
  tests/unit/scripts/test_autonomous_evolve.py

python scripts/maintenance/tune_skill_opportunity_weights.py \
  --profile unattended \
  --window-days 56

python scripts/maintenance/autonomous_evolve.py \
  --profile daily \
  --skip-policy \
  --skip-tests \
  --skip-docs \
  --evidence-tag smoke-causality-alerts-20260304 \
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
