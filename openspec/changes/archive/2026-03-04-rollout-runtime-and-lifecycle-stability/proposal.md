---
id: CHG-20260304-rollout-runtime-and-lifecycle-stability
status: accepted
owner: unassigned
date: 2026-03-04
summary: Fixed Windows task inspection/disable flows to avoid path resolution side effects when platform simulation is used in tests.
links:
  spec:
  decision:
ssot_refs: []
---

# Rollout Runtime and Lifecycle Stability

---

## Summary

- Fixed Windows task inspection/disable flows to avoid path resolution side effects
  when platform simulation is used in tests.

- Hardened autonomy-foundation rollout runtime-enforcement CI-emulator command by pinning Docker
  Compose project name so the correct runtime service is targeted.

- Stabilized process lifecycle test behavior under coverage/site initialization by launching
  the child interpreter with `-S`.

- Reformatted the `just`/CI runbook markdown to satisfy `mdformat` policy checks.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/manage_autonomy_service.py](../../../../scripts/maintenance/manage_autonomy_service.py)
- [scripts/maintenance/run_autonomy_foundation_rollout.py](../../../../scripts/maintenance/run_autonomy_foundation_rollout.py)
- [tests/unit/scripts/test_process_lifecycle.py](../../../../tests/unit/scripts/test_process_lifecycle.py)
- `docs/ssot/guides/reference/runbooks/09_JUSTFILE_AND_CI.md`

---

## Spec Delta

- Operational contract clarified: rollout CI-emulator checks must execute against the named
  autonomy compose project to avoid service lookup mismatch.

- Lifecycle test contract clarified: subprocess liveness assertions must remain deterministic
  regardless of environment-level startup hooks.

---

## Risks

- Low: removing explicit `cwd` from `schtasks` commands changes no functional dependency
  because task queries/changes are not repository-path-sensitive.

- Low: compose project name pinning assumes the canonical project name remains `di-effect-autonomy`.

---

## Validation

- Targeted container tests:

  - `tests/unit/scripts/test_manage_autonomy_service.py::test_inspect_windows_scheduler_tasks_detects_prefixed_entries`
  - `tests/unit/scripts/test_process_lifecycle.py::test_pid_is_alive_returns_false_after_process_exit`

- Policy gate rerun after spec-delta note addition.
- Full `run_autonomy_foundation_rollout --fast --keep-going` rerun.

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
