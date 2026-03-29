---
id: CHG-20260303-autonomous-skill-tune-profile-defaults
status: accepted
owner: unassigned
date: 2026-03-03
summary: Added `--skill-tune-profile` to `autonomous_evolve` so profile-level automation can select tuning strictness explicitly.
links:
  spec:
  decision:
ssot_refs: []
---

# Autonomous Skill Tune Profile Defaults

---

## Summary

- Added `--skill-tune-profile` to `autonomous_evolve` so profile-level
  automation can select tuning strictness explicitly.

- Wired sync-stage skill weight tuning to pass a resolved profile into
  `tune_skill_opportunity_weights`.

- Added profile presets and drift-guard parameters in
  `tune_skill_opportunity_weights` for safer unattended updates.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/autonomous_evolve.py](../../../../scripts/maintenance/autonomous_evolve.py)
- [scripts/maintenance/tune_skill_opportunity_weights.py](../../../../scripts/maintenance/tune_skill_opportunity_weights.py)
- [tests/unit/scripts/test_autonomous_evolve.py](../../../../tests/unit/scripts/test_autonomous_evolve.py)
- [tests/unit/scripts/test_tune_skill_opportunity_weights.py](../../../../tests/unit/scripts/test_tune_skill_opportunity_weights.py)

---

## Spec Delta

- Autonomous daily/weekly/full profiles now resolve skill tuning mode as:
  `unattended`, `supervised`, `interactive`.

- Skill-opportunity weight tuning now supports profile presets and bounded
  per-run drift controls.

---

## Risks

- If profile defaults are misconfigured, tuning may become too conservative
  or too aggressive.

- Drift-guard bounds can slow adaptation when telemetry shifts rapidly.

---

## Validation

- `pytest --no-cov tests/unit/scripts/test_autonomous_evolve.py`
- `pytest --no-cov tests/unit/scripts/test_tune_skill_opportunity_weights.py`
- `python -m scripts.run.run_policy --mode full --changed-only`
- `python -m scripts.maintenance.run_destructive_refactor_lane --evidence-tag destructive_refactor_smoke_20260303`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
