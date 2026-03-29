---
id: CHG-20260303-skill-opportunity-intelligence-and-unattended-gating
status: accepted
owner: unassigned
date: 2026-03-03
summary: Expanded opportunity discovery with semantic event parsing, blocked-status friction signals, and dynamic-domain inference with noise controls.
links:
  spec:
  decision:
ssot_refs: []
---

# Skill Opportunity Intelligence And Unattended Gating

---

## Summary

- Expanded opportunity discovery with semantic event parsing, blocked-status friction signals, and
  dynamic-domain inference with noise controls.

- Added opportunity quality metadata: `confidence`, `novelty`, `expected_roi`, and
  `priority_score`.

- Added unattended stability gating metadata: `stability_runs` and `promotion_ready`.
- Updated task sync to honor unattended risk thresholds:
  `--min-priority-score`, `--min-confidence`, `--min-expected-roi`.

- Enforced `promotion_ready` before unattended `create` task dispatch.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/discover_skill_opportunities.py](../../../../scripts/maintenance/discover_skill_opportunities.py)
- [scripts/maintenance/sync_skill_evolution_tasks.py](../../../../scripts/maintenance/sync_skill_evolution_tasks.py)
- [tests/unit/scripts/test_discover_skill_opportunities.py](../../../../tests/unit/scripts/test_discover_skill_opportunities.py)
- [tests/unit/scripts/test_sync_skill_evolution_tasks.py](../../../../tests/unit/scripts/test_sync_skill_evolution_tasks.py)
- [skills/di-effect-skill-evolution-ops/SKILL.md](../../../../skills/di-effect-skill-evolution-ops/SKILL.md)
- [skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md](../../../../skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md)
- [scripts/README.md](../../../../scripts/README.md)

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
  scripts/maintenance/discover_skill_opportunities.py \
  scripts/maintenance/sync_skill_evolution_tasks.py \
  tests/unit/scripts/test_discover_skill_opportunities.py \
  tests/unit/scripts/test_sync_skill_evolution_tasks.py

python -m pytest -q --no-cov \
  tests/unit/scripts/test_discover_skill_opportunities.py \
  tests/unit/scripts/test_sync_skill_evolution_tasks.py

python -m pytest -q --no-cov \
  tests/unit/scripts/test_tune_skill_opportunity_weights.py \
  tests/unit/scripts/test_discover_skill_opportunities.py \
  tests/unit/scripts/test_sync_skill_evolution_tasks.py \
  tests/unit/scripts/test_autonomous_evolve.py

python -m scripts.maintenance.discover_skill_opportunities \
  --output-json var/artifacts/skills/opportunities.json \
  --output-markdown var/artifacts/skills/opportunities.md

python -m scripts.maintenance.sync_skill_evolution_tasks \
  --opportunities-json var/artifacts/skills/opportunities.json \
  --report-json var/artifacts/skills/opportunity_tasks.json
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
