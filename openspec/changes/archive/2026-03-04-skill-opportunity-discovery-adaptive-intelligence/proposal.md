---
id: CHG-20260304-skill-opportunity-discovery-adaptive-intelligence
status: accepted
owner: unassigned
date: 2026-03-04
summary: Upgraded skill opportunity discovery with cross-domain conflict awareness:.
links:
  spec:
  decision:
ssot_refs: []
---

# Skill Opportunity Discovery Adaptive Intelligence

---

## Summary

- Upgraded skill opportunity discovery with cross-domain conflict awareness:

  - Added `conflict_hits` event signal when a single event maps to multiple domains.
  - Added conflict penalty to base scoring to reduce ambiguous/noisy opportunity inflation.
  - Added conflict impact to confidence estimation and rationale output.

- Added cross-run novelty decay:

  - Discovery now reads previous opportunity snapshots before ranking.
  - Persistent flat/down opportunities automatically receive novelty attenuation via
    `novelty_decay` to avoid long-tail queue crowding.

- Added adaptive domain weighting from sync outcomes:

  - Discovery now learns bounded domain multipliers from recent
    `opportunity_tasks.json` and history snapshots.

  - Positive create/reopen outcomes increase domain weight moderately.
  - Repeated low-signal skips/failed outcomes dampen domain weight moderately.

- Extended report payload:

  - `sync_feedback` diagnostics now embedded in discovery JSON.
  - Inputs now include sync feedback data sources.
  - Opportunity signals now include `conflict_hits`; scoring metadata includes
    `score_multiplier_base` and `adaptive_multiplier`.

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
python -m ruff check \
  scripts/maintenance/discover_skill_opportunities.py \
  tests/unit/scripts/test_discover_skill_opportunities.py

python -m pytest -q --no-cov \
  tests/unit/scripts/test_discover_skill_opportunities.py \
  tests/unit/scripts/test_sync_skill_evolution_tasks.py \
  tests/unit/scripts/test_tune_skill_sync_policy.py \
  tests/unit/scripts/test_autonomous_evolve.py \
  tests/unit/scripts/test_tune_skill_opportunity_weights.py

python -m scripts.maintenance.discover_skill_opportunities \
  --output-json var/artifacts/skills/opportunities.json \
  --output-markdown var/artifacts/skills/opportunities.md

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
