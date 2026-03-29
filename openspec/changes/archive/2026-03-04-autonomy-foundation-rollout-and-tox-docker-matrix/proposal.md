---
id: CHG-20260304-autonomy-foundation-rollout-and-tox-docker-matrix
status: accepted
owner: unassigned
date: 2026-03-04
summary: Add maintenance utilities and documentation for autonomy foundation rollout execution, host runtime residue.
links:
  spec:
  decision:
ssot_refs: []
---

# Add Autonomy Foundation Rollout and Tox Docker Matrix Utilities

---

## Summary

Add maintenance utilities and documentation for autonomy foundation rollout execution, host runtime residue
cleanup, and Docker-based tox matrix validation.

Key outcomes:

- Add rollout orchestration entrypoint for autonomy foundation execution flow.
- Add cleanup utility for host runtime residue state.
- Add Docker tox matrix runner for multi-version compatibility checks.
- Add and update unit tests and reference docs for the new maintenance commands.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/cleanup_host_runtime_residue.py](../../../../scripts/maintenance/cleanup_host_runtime_residue.py)
- [scripts/maintenance/run_autonomy_foundation_rollout.py](../../../../scripts/maintenance/run_autonomy_foundation_rollout.py)
- [scripts/run/run_tox_docker_matrix.py](../../../../scripts/run/run_tox_docker_matrix.py)
- [tests/unit/scripts/test_cleanup_host_runtime_residue.py](../../../../tests/unit/scripts/test_cleanup_host_runtime_residue.py)
- [tests/unit/scripts/test_run_autonomy_foundation_rollout.py](../../../../tests/unit/scripts/test_run_autonomy_foundation_rollout.py)
- [tests/unit/scripts/test_run_tox_docker_matrix.py](../../../../tests/unit/scripts/test_run_tox_docker_matrix.py)
- `docs/ssot/guides/reference/autonomy-foundation-rollout.md`
- `docs/ssot/guides/reference/README.md`
- [tools/README.md](../../../../tools/README.md)
- [tools/autonomy/README.md](../../../../tools/autonomy/README.md)

---

## Spec Delta

- Added this change note to satisfy policy spec-delta requirements.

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

## 2026-03-11 Incremental Update

- Hardened runtime matrix execution with bounded retries for transient network failures.
- Added CI helper image prefetch and switched gitlab-ci-local pull policy to `if-not-present`.
- Added py3.8 compatibility fixes in workflow summary and markdown idempotence checks.
- Updated autonomy Docker runtime to include `rsync`, required by gitlab-ci-local docker executor.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
