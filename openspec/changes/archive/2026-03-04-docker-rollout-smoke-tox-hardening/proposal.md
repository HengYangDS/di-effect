---
id: CHG-20260304-docker-rollout-smoke-tox-hardening
status: accepted
owner: unassigned
date: 2026-03-04
summary: Fixed CLI smoke `--version` detection to avoid false positives on flags like `--versions`.
links:
  spec:
  decision:
ssot_refs: []
---

# Docker Rollout Smoke and Tox Hardening

---

## Summary

- Fixed CLI smoke `--version` detection to avoid false positives on flags like `--versions`.
- Switched autonomy-foundation rollout runtime-enforcement CI-emulator lane to execute inside the
  autonomy Docker runtime.

- Hardened tox for monorepo Docker matrix execution by disabling package build in `testenv`.
- Added config-layout enforcement to reject deprecated `.txt` config files under
  `.config/tooling/agents/automation`.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/checks/check_cli_smoke.py](../../../../scripts/checks/check_cli_smoke.py)
- [scripts/maintenance/run_autonomy_foundation_rollout.py](../../../../scripts/maintenance/run_autonomy_foundation_rollout.py)
- [scripts/checks/check_config_layout.py](../../../../scripts/checks/check_config_layout.py)
- [tests/unit/scripts/test_check_cli_smoke.py](../../../../tests/unit/scripts/test_check_cli_smoke.py)
- [tests/unit/scripts/test_check_config_layout.py](../../../../tests/unit/scripts/test_check_config_layout.py)
- [tox.ini](../../../../tox.ini)
- [justfile](../../../../justfile)

---

## Spec Delta

- None (governance and runtime hardening within existing Docker-only policy).

---

## Risks

- Low: runtime-enforcement lane now depends on the autonomy runtime container entrypoint
  availability.

- Low: tox packaging behavior changed to command-only execution (expected for monorepo root).

---

## Validation

- `python -m pytest tests/unit/scripts/test_check_cli_smoke.py`
  `tests/unit/scripts/test_run_autonomy_foundation_rollout.py`
  `tests/unit/scripts/test_run_tox_docker_matrix.py -q -o addopts=''`

- `python -m pytest tests/unit/scripts/test_check_config_layout.py -q -o addopts=''`
- `python -m scripts.checks.check_config_layout`
- `python -m scripts.run.run_policy`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
