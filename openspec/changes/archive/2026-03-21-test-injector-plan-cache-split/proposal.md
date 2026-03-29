---
id: CHG-20260321-test-injector-plan-cache-split
status: accepted
owner: codex
date: 2026-03-21
summary: Split injector plan-cache and precompiled-path tests into a dedicated module.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - tests/unit/di_effect_core/test_injector.py
  - tests/unit/di_effect_core/test_injector_plan_cache.py
---

# Test Injector Plan-Cache Split

---

## Summary

Moved plan-cache and precompiled-resolution focused injector tests from `test_injector.py` into
`test_injector_plan_cache.py`.

---

## Why

`tests/unit/di_effect_core/test_injector.py` had grown into a mixed-scope file. Separating the
plan-cache cluster improves readability and future maintenance locality.

---

## Impacted Modules

- [tests/unit/di_effect_core/test_injector.py](../../../../tests/unit/di_effect_core/test_injector.py)
- [tests/unit/di_effect_core/test_injector_plan_cache.py](../../../../tests/unit/di_effect_core/test_injector_plan_cache.py)

---

## Spec Delta

No runtime behavior changes. Test intent and assertions are preserved; only module organization
changed.

---

## Risks

1. Test move can miss dependent imports or helper definitions.

---

## Validation

1. `python -m pytest tests/unit/di_effect_core/test_injector.py tests/unit/di_effect_core/test_injector_plan_cache.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Move the plan-cache/precompiled test cluster back into
   `tests/unit/di_effect_core/test_injector.py`.

1. Remove `tests/unit/di_effect_core/test_injector_plan_cache.py`.

---

## Migration Notes

No migration required; this is test-structure refactoring only.

---

## Evidence

- [tests/unit/di_effect_core/test_injector_plan_cache.py](../../../../tests/unit/di_effect_core/test_injector_plan_cache.py)
