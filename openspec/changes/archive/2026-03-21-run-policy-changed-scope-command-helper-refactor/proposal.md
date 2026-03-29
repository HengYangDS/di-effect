---
id: CHG-20260321-run-policy-changed-scope-command-helper-refactor
status: accepted
owner: codex
date: 2026-03-21
summary: Centralize changed-scope command argument assembly in run_policy.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - scripts/run/run_policy.py
---

# Run Policy Changed Scope Command Helper Refactor

---

## Summary

Extracted shared helper functions in `run_policy.py` for `--changed-only` plus `--base/--head`
argument wiring and reused them across policy command builders.

---

## Why

The policy step builder repeated the same diff-window argument blocks in multiple command branches.
Centralizing this reduces maintenance drift while preserving command order and semantics.

---

## Impacted Modules

- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)

---

## Spec Delta

No gate policy semantics changed. Only command-assembly implementation was deduplicated.

---

## Risks

1. Helper misuse could omit diff-window flags for changed-only checks.

---

## Validation

1. `python -m pytest tests/unit/scripts/test_run_policy.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Inline the prior per-command `--changed-only` / `--base` / `--head` blocks.
1. Remove `_append_diff_window` and `_append_changed_scope`.

---

## Migration Notes

No migration required. This is a command-construction refactor in policy tooling.

---

## Evidence

- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
