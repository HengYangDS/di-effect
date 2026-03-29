---
id: CHG-20260304-skill-sync-policy-canary-and-decision-diagnostics
status: accepted
owner: unassigned
date: 2026-03-04
summary: Added sync decision diagnostics to skill task sync, including `planning.skip_reasons` and capped per-opportunity skip records for unattended observability.
links:
  spec:
  decision:
ssot_refs: []
---

# Skill Sync Policy Canary And Decision Diagnostics

---

## Summary

- Added sync decision diagnostics to skill task sync, including `planning.skip_reasons` and capped
  per-opportunity skip records for unattended observability.

- Added sync policy loading (`--policy-json`) with threshold-source tracing
  (`cli|policy|default`) for `min-priority-score`, `min-confidence`, and `min-expected-roi`.

- Added unattended apply control via `--apply-mode full|canary` and
  `--canary-create-limit` to safely cap create actions per run.

- Added new tuner `tune_skill_sync_policy.py` to self-learn sync thresholds from historical task
  outcomes with profile presets and drift guards.

- Wired autonomous loop to run sync-policy tuning before task sync and use profile-aware apply mode
  (`interactive->full`, `supervised->canary(2)`, `unattended->canary(1)`).

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/sync_skill_evolution_tasks.py](../../../../scripts/maintenance/sync_skill_evolution_tasks.py)
- [scripts/maintenance/tune_skill_sync_policy.py](../../../../scripts/maintenance/tune_skill_sync_policy.py)
- [scripts/maintenance/autonomous_evolve.py](../../../../scripts/maintenance/autonomous_evolve.py)
- [tests/unit/scripts/test_sync_skill_evolution_tasks.py](../../../../tests/unit/scripts/test_sync_skill_evolution_tasks.py)
- [tests/unit/scripts/test_tune_skill_sync_policy.py](../../../../tests/unit/scripts/test_tune_skill_sync_policy.py)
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
  scripts/maintenance/sync_skill_evolution_tasks.py \
  scripts/maintenance/tune_skill_sync_policy.py \
  scripts/maintenance/autonomous_evolve.py \
  tests/unit/scripts/test_sync_skill_evolution_tasks.py \
  tests/unit/scripts/test_tune_skill_sync_policy.py \
  tests/unit/scripts/test_autonomous_evolve.py

python -m pytest -q --no-cov \
  tests/unit/scripts/test_sync_skill_evolution_tasks.py \
  tests/unit/scripts/test_tune_skill_sync_policy.py \
  tests/unit/scripts/test_autonomous_evolve.py

python -m scripts.maintenance.tune_skill_sync_policy \
  --output-json var/artifacts/skills/opportunity_sync_policy.json

python -m scripts.maintenance.sync_skill_evolution_tasks \
  --opportunities-json var/artifacts/skills/opportunities.json \
  --report-json var/artifacts/skills/opportunity_tasks.json \
  --policy-json var/artifacts/skills/opportunity_sync_policy.json \
  --apply-mode canary \
  --canary-create-limit 1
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
