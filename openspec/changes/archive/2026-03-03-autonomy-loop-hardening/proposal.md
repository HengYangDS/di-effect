---
id: CHG-20260303-autonomy-loop-hardening
status: accepted
owner: unassigned
date: 2026-03-03
summary: Harden unattended repository automation to reduce human intervention and push-time race conditions.
links:
  spec:
  decision:
ssot_refs: []
---

# Harden Unattended Autonomy Loop

---

## Summary

Harden unattended repository automation to reduce human intervention and push-time race conditions.
The update adds pre-push guard coordination for dirty-poll workers, extends skill opportunity ranking
with confidence/novelty/expected-roi/priority scoring, and introduces a local single-agent
orchestrator with scheduler support for continuous role-based execution.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.githooks/pre-push](../../../../.githooks/pre-push)
- [scripts/maintenance/autonomous_evolve.py](../../../../scripts/maintenance/autonomous_evolve.py)
- `scripts/maintenance/run_autonomous_if_dirty.py`
- [scripts/maintenance/harden_collaboration.py](../../../../scripts/maintenance/harden_collaboration.py)
- [scripts/maintenance/discover_skill_opportunities.py](../../../../scripts/maintenance/discover_skill_opportunities.py)
- [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)
- [scripts/maintenance/sync_skill_evolution_tasks.py](../../../../scripts/maintenance/sync_skill_evolution_tasks.py)
- [scripts/maintenance/run_single_agent_orchestrator.py](../../../../scripts/maintenance/run_single_agent_orchestrator.py)
- `scripts/maintenance/run_local_scheduler.py`
- [tests/unit/scripts/](../../../../tests/unit/scripts)

---

## Spec Delta

- Added this change note for governance/audit trail.

---

## Risks

- None.

---

## Validation

```bash
python -m pytest -q -n 0 --no-cov \
  tests/unit/scripts/test_discover_refactor_opportunities.py \
  tests/unit/scripts/test_discover_skill_opportunities.py \
  tests/unit/scripts/test_sync_skill_evolution_tasks.py \
  tests/unit/scripts/test_run_local_scheduler.py \
  tests/unit/scripts/test_run_single_agent_orchestrator.py \
  tests/unit/scripts/test_harden_collaboration.py \
  tests/unit/scripts/test_run_autonomous_if_dirty.py \
  tests/unit/scripts/test_schedule_autonomous_evolve.py \
  tests/unit/scripts/test_autonomous_evolve.py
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
