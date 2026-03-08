# 2026-03-06 Ty Baseline Governance Policy and Reporting

## Date

2026-03-06

---

## Summary

- Added strict governance checks for the tracked `ty` baseline artifact.
- Added reproducible baseline analytics reports for debt triage planning.
- Wired the new checks into policy and local `just` entrypoints.
- Aligned both new scripts with repository CLI config wiring and module-layout section naming rules.


**From Scope:**



- Added:
  - `scripts/checks/check_ty_baseline.py`
  - `scripts/maintenance/generate_ty_baseline_report.py`
- Updated:
  - `scripts/run/run_policy.py`
  - `justfile`

---

## Impacted Modules

- None.

---

## Spec Delta

- New command: `python -m scripts.checks.check_ty_baseline`
  - Validates baseline schema, sorting, and duplicate entries.
  - Enforces no-growth policy versus base ref by default.
- New command: `python -m scripts.maintenance.generate_ty_baseline_report`
  - Emits JSON/Markdown summary of baseline distribution.
  - Supports `--check` mode for reproducible artifact verification.
- Policy integration:
  - Added `Check ty baseline policy`.
  - Added `Check ty baseline report`.
- Local automation:
  - Added `just ty-baseline-refresh`.
  - Added `just ty-baseline-check`.
  - Added `just ty-baseline-report`.

---

## Risks

- None.

---

## Validation

- `just docker-gate-exec ci-gate args="python -m ruff format --check ..."`:

```bash
just docker-gate-exec ci-gate args="python -m ruff format --check \
  scripts/checks/check_ty_baseline.py \
  scripts/maintenance/generate_ty_baseline_report.py \
  scripts/run/run_policy.py"
```

- `just docker-gate-exec ci-gate args="python -m ruff check ..."`:

```bash
just docker-gate-exec ci-gate args="python -m ruff check \
  scripts/checks/check_ty_baseline.py \
  scripts/maintenance/generate_ty_baseline_report.py \
  scripts/run/run_policy.py"
```

- `just ty-baseline-check`
- `just ty-baseline-report`
- `just ci-strict-fastlocal`

---

## Migration Notes

- None.
