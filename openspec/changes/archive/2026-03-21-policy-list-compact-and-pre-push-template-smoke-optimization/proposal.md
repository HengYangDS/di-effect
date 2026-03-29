---
id: CHG-20260321-policy-list-compact-and-pre-push-template-smoke-optimization
status: accepted
owner: codex
date: 2026-03-21
summary: Compact policy output and make pre-push smoke checks change-scoped with parallel execution.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-007-provider-boundary-and-single-master-enforcement.md
ssot_refs:

  - scripts/run/run_policy.py
  - scripts/run/policy/listing.py
  - scripts/run/policy/execution.py
  - .githooks/pre-push
---

# Policy Output And Pre-Push Smoke Optimization

---

## Summary

Reduced gate noise and tightened hook cost based on changed scope.

1. `run_policy --list` now defaults to compact group summaries and runnable steps only.
1. `run_policy --list-verbose` preserves full run/skip plus command detail.
1. `run_policy` execution now emits group-level run/skip summaries and suppresses per-step skip spam
   unless verbose mode is enabled.

1. `pre-push` smoke path now checks CI templates only when pushed changes touch template-related
   scope, and runs template checks in parallel.

1. `pre-commit` now defaults to a fast lane that skips heavy doc hooks (`vale`, `doc-checks-fast`),
   and extends root-artifact check cache TTL to reduce repeated-run overhead.

---

## Why

The previous behavior optimized for exhaustiveness, not operator decision speed. For fast/local
loops, full skip expansion and unconditional template smoke checks consumed attention and latency
without improving signal.

---

## Impacted Modules

- [.githooks/pre-push](../../../../.githooks/pre-push)
- [.githooks/pre-commit](../../../../.githooks/pre-commit)
- [.pre-commit-config.yaml](../../../../.pre-commit-config.yaml)
- [scripts/checks/check_module_layout.py](../../../../scripts/checks/check_module_layout.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [scripts/run/policy/listing.py](../../../../scripts/run/policy/listing.py)
- [scripts/run/policy/execution.py](../../../../scripts/run/policy/execution.py)
- [scripts/run/policy/modes.py](../../../../scripts/run/policy/modes.py)
- [tests/unit/scripts/test_check_module_layout.py](../../../../tests/unit/scripts/test_check_module_layout.py)
- `tests/unit/scripts/test_run_policy.py`

---

## Spec Delta

No boundary policy semantics changed. This change optimizes execution/listing behavior while keeping
strict-mode governance and required markers intact.

---

## Risks

1. Push-diff scope can be unavailable for some ref payloads; hook falls back to conservative checks.
1. Compact list mode may hide skip detail unless operators use `--list-verbose`.

---

## Validation

1. `python -m pytest --no-cov tests/unit/scripts/test_run_policy.py tests/unit/scripts/test_check_execution_boundary.py tests/unit/scripts/test_harden_collaboration.py`
1. `python -m ruff check scripts/run/run_policy.py scripts/run/policy/listing.py scripts/run/policy/execution.py scripts/run/policy/modes.py tests/unit/scripts/test_run_policy.py .githooks/pre-push`
1. `python -m ruff check .githooks/pre-commit`
1. `python -m pytest --no-cov tests/unit/scripts/test_check_module_layout.py`
1. `python -m scripts.run.run_policy --list --mode fast`
1. `python -m scripts.run.run_policy --list --mode fast --list-verbose`

---

## Rollback

1. Revert this change note and the modified policy/hook files.
1. Restore old pre-push smoke path through `run_ci_pipeline --check-hosted-templates` for non-strict
   mode.

1. Set `DI_EFFECT_PRE_COMMIT_ENFORCE_DOC_HEAVY=1` (or revert `.githooks/pre-commit`) to re-enable
   heavy doc hooks during commit.

1. Restore full per-step list and per-step skip emission in policy listing/execution.

---

## Migration Notes

No migration required. Operators can opt into previous full list detail using `--list-verbose`.
Operators can opt into full doc enforcement in pre-commit using
`DI_EFFECT_PRE_COMMIT_ENFORCE_DOC_HEAVY=1`.

---

## Evidence

- [scripts/run/policy/listing.py](../../../../scripts/run/policy/listing.py)
- [scripts/run/policy/execution.py](../../../../scripts/run/policy/execution.py)
- [.githooks/pre-commit](../../../../.githooks/pre-commit)
- [.pre-commit-config.yaml](../../../../.pre-commit-config.yaml)
- [scripts/checks/check_module_layout.py](../../../../scripts/checks/check_module_layout.py)
- [.githooks/pre-push](../../../../.githooks/pre-push)
