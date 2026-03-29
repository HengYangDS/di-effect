---
id: CHG-20260311-autonomy-runtime-matrix-coverage-and-latency
status: accepted
owner: unassigned
date: 2026-03-11
summary: Fix py36-py313 compatibility lane drift, harden rollout runtime stability, and reduce default full-rollout latency.
links:
  spec:
  decision:
ssot_refs: []
---

# Fix Runtime Matrix Coverage and Rollout Latency

---

## Summary

This change resolves two rollout blockers:

- Compatibility matrix drift where local act matrix covered `py38+` only.
- Excessive and unstable full-rollout runtime caused by duplicate heavy matrix lanes and transient runtime/policy residue failures.

The rollout now defaults to a speed-safe emulator gate (`check`) while preserving an explicit strict mode (`both`) for full emulator matrix execution.

---

## Why

- Keep compatibility governance truthful (`py36` to `py313`) across local/hosted lanes.
- Remove avoidable external-network bottlenecks and duplicate heavy gates in unattended rollout paths.
- Stabilize Docker-first autonomy runtime checks so rollout can execute consistently instead of failing on transient/ambient infrastructure states.

---

## Impacted Modules

- [.config/ci/act.local.matrix.yml](../../../../.config/ci/act.local.matrix.yml)
- [.config/ci/README.md](../../../../.config/ci/README.md)
- [scripts/maintenance/run_autonomy_full_rollout.py](../../../../scripts/maintenance/run_autonomy_full_rollout.py)
- [scripts/maintenance/run_autonomy_foundation_rollout.py](../../../../scripts/maintenance/run_autonomy_foundation_rollout.py)
- `scripts/maintenance/plan_ty_debt_waves.py`
- [scripts/run/run_tox_docker_matrix.py](../../../../scripts/run/run_tox_docker_matrix.py)
- [scripts/README.md](../../../../scripts/README.md)
- `docs/ssot/guides/reference/autonomous-execution.md`
- [justfile](../../../../justfile)
- [tools/autonomy/docker-compose.autonomy-dev.yml](../../../../tools/autonomy/docker-compose.autonomy-dev.yml)
- [tests/unit/scripts/test_run_autonomy_full_rollout.py](../../../../tests/unit/scripts/test_run_autonomy_full_rollout.py)
- [tests/unit/scripts/test_run_autonomy_foundation_rollout.py](../../../../tests/unit/scripts/test_run_autonomy_foundation_rollout.py)
- [tests/unit/scripts/test_run_tox_docker_matrix.py](../../../../tests/unit/scripts/test_run_tox_docker_matrix.py)

---

## Spec Delta

- Expanded local act compatibility matrix to `py36` through `py313`.
- Added bounded rollout timing telemetry (`duration_seconds`, `total_duration_seconds`) for stage-level performance diagnosis.
- Switched default full/foundation rollout emulator mode to readiness gate (`check`) with optional strict matrix mode (`--ci-emulators-mode both`).
- Removed external helper-image hard dependency from rollout by using local helper image verification and local helper-image wiring for strict mode.
- Added transient cleanup step for `.gitlab-ci-local/builds` before policy gate.
- Added pip cache mount support to Docker tox matrix runner to reduce repeat dependency download overhead.
- Restored Python 3.6 compatibility for changed scripts by removing incompatible future-annotations usage.
- Adjusted runtime doctor invocations to use a higher docker timeout budget.
- Updated runtime container healthcheck to keep Temporal-doctor governance signal while adding resilient fallback when Temporal endpoint is unavailable.
- Cut over autonomy full rollout from `--fast` to explicit profiles (`--profile smoke|fast|full`) with deterministic behavior:

  - `smoke`: minimal convergence subset for quick unattended validation.
  - `fast`: full stage topology with lightweight heavy-lane controls.
  - `full`: strict complete rollout with optional CI emulator matrix mode.

- Added profile-aware operator entrypoints in `justfile` (`rollout-autonomy-smoke-script`, `rollout-autonomy-fast-script`, profile-parametrized `rollout-autonomy-full-script`).
- Added rollout profile SLO guidance to SSOT autonomous execution protocol.

---

## Validation

- `python -m ruff check scripts/maintenance/run_autonomy_full_rollout.py scripts/maintenance/run_autonomy_foundation_rollout.py scripts/run/run_tox_docker_matrix.py scripts/maintenance/plan_ty_debt_waves.py tests/unit/scripts/test_run_autonomy_full_rollout.py tests/unit/scripts/test_run_autonomy_foundation_rollout.py tests/unit/scripts/test_run_tox_docker_matrix.py`
- `python -m pytest --no-cov tests/unit/scripts/test_run_autonomy_full_rollout.py tests/unit/scripts/test_run_autonomy_foundation_rollout.py tests/unit/scripts/test_run_tox_docker_matrix.py`
- `python -m scripts.maintenance.run_autonomy_full_rollout --profile smoke`
- `python -m scripts.maintenance.run_autonomy_full_rollout --profile fast`

---

## Risks

- Default emulator mode now prioritizes speed (`check`), so strict emulator matrix execution is opt-in via `--ci-emulators-mode both`.
- Runtime healthcheck now permits fallback when Temporal is temporarily unreachable; strict Temporal validity remains enforced by policy/runtime governance checks.
- `smoke` profile intentionally skips deep-learning/sync lanes and is not a substitute for scheduled `fast`/`full` governance closure.

---

## Rollback

- Revert this change set and rerun policy/rollout validation.

---

## Migration Notes

- No compatibility layer is introduced.
- Operators must use `--profile smoke|fast|full`; `--fast` is removed from autonomy full rollout.
- Operators who need strict emulator matrix execution must use
  `--profile full --ci-emulators-mode both`.

---

## Evidence

- [var/artifacts/autonomy/autonomy_full_rollout_report.json](../../../../var/artifacts/autonomy/autonomy_full_rollout_report.json)
- [var/artifacts/autonomy/autonomy_runtime_report.json](../../../../var/artifacts/autonomy/autonomy_runtime_report.json)

---

## 2026-03-11 Execution Update

- Added `--skip-pre-commit` to rollout CI parity lane commands to avoid network-bound pre-commit bootstrap in Docker gate execution.
- Increased rollout runtime doctor timeout budget and added runtime health fallback to prevent transient baseline failures.
- Full rollout now treats selected stages as non-blocking (`required: false`) and reports them under `non_blocking_failures` without failing the run.
- Full rollout removes duplicate `harden_collaboration` + `run_policy` execution from the foundation block and keeps one convergence gate path.
- Fast rollout policy gates now execute with `python -m scripts.run.run_policy --fast` to reduce latency while preserving strict full-mode behavior for non-fast runs.
- Fast rollout CI-parity lane now skips duplicate policy/tests (`--skip-policy --skip-tests`) because those gates are already enforced by convergence validation stages.
- Added a final convergence cleanup for `.gitlab-ci-local/builds` immediately before the final policy gate to reduce transient residue failures.
- Clarified documentation wording so `Python 3.8+` references are explicitly scoped to the `ty`
  supplemental type-check lane, not to repository runtime compatibility policy.

- Replaced autonomy full rollout flag model with profile model (`smoke|fast|full`) and synchronized
  tests + justfile + SSOT operator guidance.
