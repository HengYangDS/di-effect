---
id: CHG-20260308-work-tracking-provider-cli-hygiene
status: withdrawn
owner: architecture-committee
date: 2026-03-08
summary: Harden work-tracking provider CLI quality and mismatch behavior coverage.
links:
  spec: openspec/specs/active/0008-provider-boundary-and-control-plane-lock.md
  decision: openspec/decisions/active/0007-provider-boundary-and-single-master-enforcement.md
ssot_refs:
  - docs/ssot/planning/02/09_PROVIDER_READINESS_BOUNDARY_PRODUCTIONIZATION_PLAN.md
---

# Work-Tracking Provider CLI Hygiene

---

## Summary

Remove unused runtime artifacts in `run_work_tracking_provider` and add explicit test coverage for
MCP profile/provider mismatch failure semantics.

---

## Why

- Keep CLI checks lint-clean to avoid hidden hook failures in unattended batches.
- Ensure profile/provider mismatch handling is tested as a blocking path.

---

## Impacted Modules

- `scripts/run/run_work_tracking_provider.py`
- `tests/unit/scripts/test_run_work_tracking_provider.py`

---

## Spec Delta

- No behavior scope expansion; strictness and test coverage are aligned with existing lock contract.

---

## Risks

- Minimal; changes are structural cleanup plus tests.

---

## Validation

- `python -m ruff check scripts/run/run_work_tracking_provider.py`
- `pytest --no-cov -q tests/unit/scripts/test_run_work_tracking_provider.py`
- `python -m scripts.checks.check_spec_deltas`
- `python -m scripts.run.run_doc_checks_fast`

---

## Rollback

- Revert this change set.

---

## Migration Notes

- None.

---

## Evidence

- Local unit test and lint outputs.
