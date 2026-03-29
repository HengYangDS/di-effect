---
id: CHG-20260304-autonomy-service-runtime-cli-updates
status: accepted
owner: unassigned
date: 2026-03-04
summary: Update autonomy runtime and service maintenance CLI workflows, plus associated scheduler wiring and.
links:
  spec:
  decision:
ssot_refs: []
---

# Refine Autonomy Runtime/Service CLI Controls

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

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/manage_autonomy_runtime.py](../../../../scripts/maintenance/manage_autonomy_runtime.py)
- [scripts/maintenance/manage_autonomy_service.py](../../../../scripts/maintenance/manage_autonomy_service.py)
- `scripts/maintenance/schedule_autonomous_evolve.py`
- [tests/unit/scripts/test_manage_autonomy_runtime.py](../../../../tests/unit/scripts/test_manage_autonomy_runtime.py)
- [tests/unit/scripts/test_manage_autonomy_service.py](../../../../tests/unit/scripts/test_manage_autonomy_service.py)
- `tests/unit/scripts/test_schedule_autonomous_evolve.py`
- [scripts/README.md](../../../../scripts/README.md)
- `docs/ssot/guides/reference/runbook-registry.md`
- [justfile](../../../../justfile)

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
