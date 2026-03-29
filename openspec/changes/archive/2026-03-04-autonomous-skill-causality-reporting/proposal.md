---
id: CHG-20260304-autonomous-skill-causality-reporting
status: accepted
owner: unassigned
date: 2026-03-04
summary: Added autonomous-cycle causal comparison reporting for skill evolution:.
links:
  spec:
  decision:
ssot_refs: []
---

# Autonomous Skill Causality Reporting

---

## Summary

- Added autonomous-cycle causal comparison reporting for skill evolution:

  - captures pre/post snapshots of `opportunity_weights.json` and `opportunities.json`
  - computes global/domain weight deltas
  - computes opportunity ranking/score deltas
  - infers domain-level linkage between multiplier shifts and score shifts.

- `autonomous_evolve` now writes:

  - `var/evidence/<tag>/skill-opportunity-causality.json`
  - embeds report payload and path into `autonomous-evolve.json` summary.

- Added step-status awareness (`ok|failed|missing`) for
  `tune_skill_opportunity_weights`, `discover_skill_opportunities`, and
  `sync_skill_evolution_tasks` to gate analysis readiness.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/autonomous_evolve.py](../../../../scripts/maintenance/autonomous_evolve.py)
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
  scripts/maintenance/autonomous_evolve.py \
  tests/unit/scripts/test_autonomous_evolve.py

python -m pytest -q --no-cov \
  tests/unit/scripts/test_autonomous_evolve.py \
  tests/unit/scripts/test_tune_skill_opportunity_weights.py \
  tests/unit/scripts/test_discover_skill_opportunities.py \
  tests/unit/scripts/test_tune_skill_sync_policy.py \
  tests/unit/scripts/test_sync_skill_evolution_tasks.py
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
