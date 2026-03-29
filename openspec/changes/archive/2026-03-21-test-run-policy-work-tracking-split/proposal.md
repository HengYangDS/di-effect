---
id: CHG-20260321-test-run-policy-work-tracking-split
status: accepted
owner: codex
date: 2026-03-21
summary: Split work-tracking policy-step tests into a dedicated module.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - tests/unit/scripts/test_run_policy.py
  - tests/unit/scripts/test_run_policy_work_tracking.py
---

# Test Run Policy Work-Tracking Split

---

## Summary

Moved work-tracking focused `run_policy` step tests out of `test_run_policy.py` into
`test_run_policy_work_tracking.py` to reduce single-module size and keep test intent grouped by
domain.

---

## Why

`tests/unit/scripts/test_run_policy.py` exceeded module-size thresholds and mixed unrelated test
concerns. Splitting work-tracking assertions reduces local complexity and improves navigability.

---

## Impacted Modules

- `tests/unit/scripts/test_run_policy.py`
- [tests/unit/scripts/test_run_policy_work_tracking.py](../../../../tests/unit/scripts/test_run_policy_work_tracking.py)

---

## Spec Delta

No behavior change in production code. Test coverage for work-tracking policy-step command assembly
remains identical, but lives in a dedicated test module.

---

## Risks

1. Test relocation can accidentally drop assertions if copy/delete steps diverge.
1. Future test additions may drift back into monolithic files without periodic split discipline.

---

## Validation

1. `python -m pytest tests/unit/scripts/test_run_policy.py tests/unit/scripts/test_run_policy_work_tracking.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Move the six work-tracking tests back into `tests/unit/scripts/test_run_policy.py`.
1. Delete `tests/unit/scripts/test_run_policy_work_tracking.py`.

---

## Migration Notes

No runtime migration is required. This is test-only structural refactoring.

---

## Evidence

- [tests/unit/scripts/test_run_policy_work_tracking.py](../../../../tests/unit/scripts/test_run_policy_work_tracking.py)
