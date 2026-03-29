---
id: CHG-20260310-opaque-stage-marker-doc-gate
status: draft
owner: architecture-committee
date: 2026-03-10
summary: Enforce semantic stage naming by integrating opaque-stage marker checks into fast doc gates and expanding planning-domain coverage.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md
  - docs/ssot/planning/02/13-information-architecture-canonicalization-plan.md
---

# Opaque Stage Marker Doc-Gate Integration

---

## Summary

Integrated opaque-stage marker enforcement into the fast documentation gate path and expanded
checker coverage to planning directories, so semantic stage naming is validated on every doc check
run.

---

## Why

Semantic stage naming is the canonical policy for enterprise cutover execution. Opaque `P*` markers
can re-enter planning surfaces when edits bypass strict stage semantics. The repository had an
existing checker (`check_opaque_stage_markers`) but it was not part of the fast doc-check path.

---

## Impacted Modules

- [scripts/checks/check_opaque_stage_markers.py](../../../../scripts/checks/check_opaque_stage_markers.py)
- [scripts/run/doc_checks_plan.py](../../../../scripts/run/doc_checks_plan.py)
- [tests/unit/scripts/test_check_opaque_stage_markers.py](../../../../tests/unit/scripts/test_check_opaque_stage_markers.py)
- [tests/unit/scripts/test_doc_checks_plan_math_formulas.py](../../../../tests/unit/scripts/test_doc_checks_plan_math_formulas.py)

---

## Spec Delta

1. Make `check_opaque_stage_markers` a mandatory step in `run_doc_checks_fast` via the doc-check
   plan.

1. Expand checker scope from a narrow file list to mixed file/directory targets, including the full
   `docs/ssot/planning/02` domain.

1. Keep enforcement deterministic: missing configured paths are treated as explicit violations.

---

## Risks

- Broader directory scanning may report new violations in previously unchecked files.
- Missing configured target paths are treated as hard failures by design.

---

## Validation

- `python -m ruff check scripts/checks/check_opaque_stage_markers.py scripts/run/doc_checks_plan.py tests/unit/scripts/test_check_opaque_stage_markers.py tests/unit/scripts/test_doc_checks_plan_math_formulas.py`
- `python -m pytest --no-cov tests/unit/scripts/test_check_opaque_stage_markers.py tests/unit/scripts/test_doc_checks_plan_math_formulas.py tests/unit/scripts/test_doc_checks_mermaid_command.py tests/unit/scripts/test_run_cutover_stage_rollout.py`
- `python -m scripts.run.run_doc_checks_fast`

---

## Rollback

Revert this change set as one unit to restore previous doc-check gate wiring and checker scope.

---

## Migration Notes

No data migration is required. The operational change is immediate gate enforcement on subsequent
doc-check executions.

---

## Evidence

- Fast doc-check output includes the `Check opaque stage markers` lane.
- Cutover-stage strict run reports include opaque-stage marker validation under `legacy_erasure`.
