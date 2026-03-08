# Docker Rollout Smoke and Tox Hardening

## Date

2026-03-04

---

## Summary

- Fixed CLI smoke `--version` detection to avoid false positives on flags like `--versions`.
- Switched P0~P6 rollout P4 CI-emulator lane to execute inside the autonomy Docker runtime.
- Hardened tox for monorepo Docker matrix execution by disabling package build in `testenv`.
- Added config-layout enforcement to reject legacy `.txt` config files under
  `.config/tooling/agents/automation`.

---

## Impacted Modules

- `scripts/checks/check_cli_smoke.py`
- `scripts/maintenance/run_autonomy_foundation_rollout.py`
- `scripts/checks/check_config_layout.py`
- `tests/unit/scripts/test_check_cli_smoke.py`
- `tests/unit/scripts/test_check_config_layout.py`
- `tox.ini`
- `justfile`

---

## Spec Delta

- None (governance and runtime hardening within existing Docker-only policy).

---

## Risks

- Low: P4 now depends on the autonomy runtime container entrypoint availability.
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

## Migration Notes

- None.
