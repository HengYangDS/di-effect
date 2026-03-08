# Refine Autonomy Runtime/Service CLI Controls

## Date

2026-03-04

---

## Summary

Update autonomy runtime and service maintenance CLI workflows, plus associated scheduler wiring and
test coverage.

Key outcomes:

- Extend maintenance CLI behavior for autonomy runtime/service operations.
- Update scheduler wiring and task command references in maintenance entrypoints.
- Refresh runbook references and script index entries for the updated commands.
- Add/adjust unit tests covering updated runtime, service, and scheduler behaviors.

---

## Impacted Modules

- `scripts/maintenance/manage_autonomy_runtime.py`
- `scripts/maintenance/manage_autonomy_service.py`
- `scripts/maintenance/schedule_autonomous_evolve.py`
- `tests/unit/scripts/test_manage_autonomy_runtime.py`
- `tests/unit/scripts/test_manage_autonomy_service.py`
- `tests/unit/scripts/test_schedule_autonomous_evolve.py`
- `scripts/README.md`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`
- `justfile`

---

## Spec Delta

- Added this change note for governance and policy compliance.

---

## Risks

- None.

---

## Validation

- None.

---

## Migration Notes

- None.
