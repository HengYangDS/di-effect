---
id: CHG-20260321-check-config-layout-scalar-hook-helper-refactor
status: accepted
owner: codex
date: 2026-03-21
summary: Consolidate scalar-match and pre-commit hook-arg checks in check_config_layout.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - scripts/checks/check_config_layout.py
---

# Check Config Layout Scalar And Hook Helper Refactor

---

## Summary

Refactored repeated scalar comparison branches and pre-commit hook arg validation branches into
shared helpers in `check_config_layout.py`.

---

## Why

The file had repeated equality-check and missing-hook patterns. Shared helpers reduce divergence
risk while preserving existing messages and behavior.

---

## Impacted Modules

- [scripts/checks/check_config_layout.py](../../../../scripts/checks/check_config_layout.py)

---

## Spec Delta

No policy semantics changed. The checker still emits the same violation categories and messages.

---

## Risks

1. Helper parameter wiring errors could suppress or rename diagnostics.

---

## Validation

1. `python -m pytest tests/unit/scripts/test_check_config_layout.py --no-cov`
1. `python -m scripts.checks.check_config_layout`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Restore dedicated `_check_bool_match` / `_check_int_match` / `_check_str_match` inline logic.
1. Restore per-hook missing/indent checks in each pre-commit validator function.

---

## Migration Notes

No migration required. This is an internal checker implementation refactor.

---

## Evidence

- [scripts/checks/check_config_layout.py](../../../../scripts/checks/check_config_layout.py)
