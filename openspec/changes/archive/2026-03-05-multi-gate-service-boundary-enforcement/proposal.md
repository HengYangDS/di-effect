---
id: CHG-20260305-multi-gate-service-boundary-enforcement
status: accepted
owner: unassigned
date: 2026-03-05
summary: Added explicit multi-gate Docker service partitioning for quality/runtime lanes.
links:
  spec:
  decision:
ssot_refs: []
---

# Multi-Gate Docker Service Boundary Enforcement

---

## Summary

- Added explicit multi-gate Docker service partitioning for quality/runtime lanes.
- Extended execution-boundary policy with gate service registry and recipe-to-service routing map.
- Hardened `check_execution_boundary` to fail when mapped recipes do not target expected services.
- Routed `just` CI/test/emulator lanes to `ci-gate`, docs lanes to
  `docs-gate`, and security scans to `security-gate`.

- Added matching gate services in autonomy compose runtime and updated execution-boundary tests.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [tools/autonomy/docker-compose.autonomy-dev.yml](../../../../tools/autonomy/docker-compose.autonomy-dev.yml)
- [justfile](../../../../justfile)
- [.config/tooling/repo/execution_boundary.toml](../../../../.config/tooling/repo/execution_boundary.toml)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/execution_boundary_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/execution_boundary_policy.py)
- [scripts/checks/check_execution_boundary.py](../../../../scripts/checks/check_execution_boundary.py)
- [tests/unit/scripts/test_check_execution_boundary.py](../../../../tests/unit/scripts/test_check_execution_boundary.py)
- [tests/unit/di_effect_tooling/test_execution_boundary_policy.py](../../../../tests/unit/di_effect_tooling/test_execution_boundary_policy.py)
- `docs/ssot/guides/reference/autonomous-execution.md`

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- `python -m scripts.checks.check_execution_boundary`
- `docker compose -f tools/autonomy/docker-compose.autonomy-dev.yml config --services`
- `python -m scripts.run.run_tests --no-coverage --no-report`
  `tests/unit/scripts/test_check_execution_boundary.py`
  `tests/unit/di_effect_tooling/test_execution_boundary_policy.py`

- `DI_EFFECT_PRE_PUSH_STRICT=1 python .githooks/pre-push`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
