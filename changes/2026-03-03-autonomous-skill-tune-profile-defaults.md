# Autonomous Skill Tune Profile Defaults

## Date

2026-03-03

---

## Summary

- Added `--skill-tune-profile` to `autonomous_evolve` so profile-level
  automation can select tuning strictness explicitly.
- Wired sync-stage skill weight tuning to pass a resolved profile into
  `tune_skill_opportunity_weights`.
- Added profile presets and drift-guard parameters in
  `tune_skill_opportunity_weights` for safer unattended updates.

---

## Impacted Modules

- `scripts/maintenance/autonomous_evolve.py`
- `scripts/maintenance/tune_skill_opportunity_weights.py`
- `tests/unit/scripts/test_autonomous_evolve.py`
- `tests/unit/scripts/test_tune_skill_opportunity_weights.py`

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

## Migration Notes

- None.
