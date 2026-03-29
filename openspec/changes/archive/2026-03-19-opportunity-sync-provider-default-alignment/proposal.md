---
id: CHG-20260319-opportunity-sync-provider-default-alignment
status: accepted
owner: unassigned
date: 2026-03-19
summary: Align opportunity task sync fallback provider with control-plane default (`gitlab`).
links:
  spec:
  decision:
ssot_refs: []
---

# Opportunity sync provider default alignment

---

## Summary

- Update `sync_refactor_opportunity_tasks` task operation helpers to resolve provider through
  `_resolve_work_provider`.

- Update `sync_skill_evolution_tasks` task operation helpers to use the same provider resolver.
- Change missing-attribute fallback from `decp2` to `gitlab` in both scripts.
- Change task-adapter shared fallback in `di_effect_tooling.work_tracking.tasks` from `decp2` to
  `gitlab`.

- Add unit tests to lock the new fallback behavior.

---

## Why

- Keep task sync execution aligned with current single-master default (`gitlab`).
- Remove hidden legacy-control-plane-first behavior when callers pass incomplete args objects.
- Preserve explicit provider override behavior (`--work-provider` still wins).

---

## Validation

- `python -m pytest --no-cov -q tests/unit/scripts/test_sync_refactor_opportunity_tasks.py tests/unit/scripts/test_sync_skill_evolution_tasks.py`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [scripts/maintenance/sync_refactor_opportunity_tasks.py](../../../../scripts/maintenance/sync_refactor_opportunity_tasks.py)
- [scripts/maintenance/sync_skill_evolution_tasks.py](../../../../scripts/maintenance/sync_skill_evolution_tasks.py)
- [packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py)
- [tests/unit/di_effect_tooling/test_work_tracking_tasks.py](../../../../tests/unit/di_effect_tooling/test_work_tracking_tasks.py)
- [tests/unit/scripts/test_sync_refactor_opportunity_tasks.py](../../../../tests/unit/scripts/test_sync_refactor_opportunity_tasks.py)
- [tests/unit/scripts/test_sync_skill_evolution_tasks.py](../../../../tests/unit/scripts/test_sync_skill_evolution_tasks.py)

---

## Spec Delta

- None (fallback provider alignment and regression tests only).

---

## Risks

- Low: behavior changes only when `work_provider` is absent on args-like objects.

---

## Rollback

- Restore hard-coded fallback from `gitlab` to `decp2` in both task sync scripts.

---

## Migration Notes

- Existing callers that already set `work_provider` are unaffected.
- Args-like test doubles or wrapper calls that omit `work_provider` now align to `gitlab`.

---

## Evidence

- [tests/unit/scripts/test_sync_refactor_opportunity_tasks.py](../../../../tests/unit/scripts/test_sync_refactor_opportunity_tasks.py)
- [tests/unit/scripts/test_sync_skill_evolution_tasks.py](../../../../tests/unit/scripts/test_sync_skill_evolution_tasks.py)
