---
id: CHG-20260321-test-pipeline-step-factory-split
status: accepted
owner: codex
date: 2026-03-21
summary: Split pipeline step-factory tests from the monolithic pipeline DSL suite.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - tests/unit/di_effect_data/test_pipeline.py
  - tests/unit/di_effect_data/test_pipeline_step_factories.py
---

# Test Pipeline Step Factory Split

---

## Summary

Moved step-factory focused tests (`extract_step`, `load_step`, `sql_step`, `dolphindb_step`) into a
dedicated suite and kept `test_pipeline.py` focused on pipeline DSL/spec/plan behavior.

---

## Why

`test_pipeline.py` had grown into mixed concerns and became harder to navigate. The split improves
test intent clarity and makes future pipeline DSL regressions easier to isolate.

---

## Impacted Modules

- [tests/unit/di_effect_data/test_pipeline.py](../../../../tests/unit/di_effect_data/test_pipeline.py)
- [tests/unit/di_effect_data/test_pipeline_step_factories.py](../../../../tests/unit/di_effect_data/test_pipeline_step_factories.py)

---

## Spec Delta

No runtime behavior change. Test coverage scope remains equivalent, only reorganized by concern.

---

## Risks

1. Test collection drift if imports/constants moved incorrectly.

---

## Validation

1. `python -m pytest tests/unit/di_effect_data/test_pipeline.py tests/unit/di_effect_data/test_pipeline_step_factories.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Move step-factory tests back into `tests/unit/di_effect_data/test_pipeline.py`.
1. Delete `tests/unit/di_effect_data/test_pipeline_step_factories.py`.

---

## Migration Notes

No migration required. This is a test-file structure refactor only.

---

## Evidence

- [tests/unit/di_effect_data/test_pipeline.py](../../../../tests/unit/di_effect_data/test_pipeline.py)
- [tests/unit/di_effect_data/test_pipeline_step_factories.py](../../../../tests/unit/di_effect_data/test_pipeline_step_factories.py)
