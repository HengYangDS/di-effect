---
id: CHG-20260321-check-module-layout-directional-helper-refactor
status: accepted
owner: codex
date: 2026-03-21
summary: Extract shared directional blank-count and nearest-node helpers in check_module_layout.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - scripts/checks/check_module_layout.py
---

# Check Module Layout Directional Helper Refactor

---

## Summary

Refactored duplicated directional scanning logic in `check_module_layout.py` by introducing:
`_count_blank_in_direction` and `_nearest_node`.

---

## Why

Before this change, previous/next variants repeated almost the same loops. Shared directional
helpers reduce branch duplication and keep behavior alignment explicit.

---

## Impacted Modules

- [scripts/checks/check_module_layout.py](../../../../scripts/checks/check_module_layout.py)

---

## Spec Delta

No behavior change expected. Existing validation decisions are preserved while implementation is
centralized.

---

## Risks

1. Direction-flag mistakes could alter divider-spacing diagnostics.

---

## Validation

1. `python -m scripts.checks.check_module_layout`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Restore dedicated previous/next and before/after loop implementations.
1. Remove `_count_blank_in_direction` and `_nearest_node`.

---

## Migration Notes

No migration needed; this is a code-structure refactor in lint tooling.

---

## Evidence

- [scripts/checks/check_module_layout.py](../../../../scripts/checks/check_module_layout.py)
