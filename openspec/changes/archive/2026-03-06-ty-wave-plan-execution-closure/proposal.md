---
id: CHG-20260306-ty-wave-plan-execution-closure
status: accepted
owner: unassigned
date: 2026-03-06
summary: Completed end-to-end execution hardening for ty baseline governance beyond fail-on-new checks.
links:
  spec:
  decision:
ssot_refs: []
---

# 2026-03-06 Ty Wave-Plan Execution Closure

---

## Summary

- Completed end-to-end execution hardening for ty baseline governance beyond fail-on-new checks.
- Added deterministic debt-wave planning artifacts to convert baseline backlog into executable batches.
- Aligned policy and runbook surfaces so daily control-lane and accelerated
  closure both include ty debt governance.

**From Scope:**

- Added:

  - `scripts/maintenance/plan_ty_debt_waves.py`
  - `tests/unit/scripts/test_plan_ty_debt_waves.py`

- Updated:

  - [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
  - [justfile](../../../../justfile)
  - [scripts/README.md](../../../../scripts/README.md)
  - `docs/ssot/guides/reference/runbooks/03_TESTS_AND_DOCS.md`
  - `docs/ssot/guides/reference/runbooks/09_JUSTFILE_AND_CI.md`
  - `docs/ssot/guides/reference/runbooks/10_GOVERNANCE_ROLLOUT_AND_CLOSURE.md`

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- None.

---

## Spec Delta

- New command: `python -m scripts.maintenance.plan_ty_debt_waves`

  - Reads `rules/lint/baselines/ty-baseline.json`.
  - Produces deterministic wave plans:

    - [var/reports/quality/ty-baseline-wave-plan.json](../../../../var/reports/quality/ty-baseline-wave-plan.json)
    - [var/reports/quality/ty-baseline-wave-plan.md](../../../../var/reports/quality/ty-baseline-wave-plan.md)

  - Supports `--check`, `--changed-only`, `--wave-target`, and `--max-waves`.

- Policy integration changes:

  - `Check ty baseline report` changed to generation mode under changed-only scope.
  - Added `Generate ty baseline debt wave plan` under changed-only scope.

- justfile additions:

  - `ty-baseline-report-check`
  - `ty-baseline-wave-plan`
  - `ty-baseline-wave-plan-check`
  - `ty-baseline-report` now generates artifacts (not check-only).

---

## Risks

- None.

---

## Validation

- `python -m pytest tests/unit/scripts/test_plan_ty_debt_waves.py`
- `just docker-gate-exec ci-gate args="python -m ruff format --check ..."`:

```bash
just docker-gate-exec ci-gate args="python -m ruff format --check \
  scripts/maintenance/plan_ty_debt_waves.py \
  tests/unit/scripts/test_plan_ty_debt_waves.py \
  scripts/run/run_policy.py"
```

- `just docker-gate-exec ci-gate args="python -m ruff check ..."`:

```bash
just docker-gate-exec ci-gate args="python -m ruff check \
  scripts/maintenance/plan_ty_debt_waves.py \
  tests/unit/scripts/test_plan_ty_debt_waves.py \
  scripts/run/run_policy.py"
```

- `just ty-baseline-check`
- `just ty-baseline-report`
- `just ty-baseline-wave-plan`
- `just ci-strict-fastlocal`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
