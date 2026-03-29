---
id: CHG-20260321-test-metadata-step-semantics-split
status: accepted
owner: codex
date: 2026-03-21
summary: Split step-semantics metadata tests into a dedicated module.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - tests/unit/di_effect_data/test_metadata.py
  - tests/unit/di_effect_data/test_metadata_step_semantics.py
---

# Test Metadata Step Semantics Split

---

## Summary

Moved step-level metadata semantics tests from `test_metadata.py` to
`test_metadata_step_semantics.py`, including local constants/helpers used only by that cluster.

---

## Why

`tests/unit/di_effect_data/test_metadata.py` exceeded soft size thresholds and mixed registry-level
validation with detailed step-semantics scenarios. The split narrows each module responsibility.

---

## Impacted Modules

- [tests/unit/di_effect_data/test_metadata.py](../../../../tests/unit/di_effect_data/test_metadata.py)
- [tests/unit/di_effect_data/test_metadata_step_semantics.py](../../../../tests/unit/di_effect_data/test_metadata_step_semantics.py)

---

## Spec Delta

No runtime behavior changed. Test assertions for metadata step semantics remain intact, but are now
grouped in a dedicated module.

---

## Risks

1. Split operations can leave stale imports/constants in the original module.
1. Future additions may reintroduce semantics cases into the generic metadata test file.

---

## Validation

1. `python -m pytest tests/unit/di_effect_data/test_metadata.py tests/unit/di_effect_data/test_metadata_step_semantics.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Move step-semantics tests back into `tests/unit/di_effect_data/test_metadata.py`.
1. Remove `tests/unit/di_effect_data/test_metadata_step_semantics.py`.

---

## Migration Notes

No data or runtime migration needed; this is test-structure refactoring only.

---

## Evidence

- [tests/unit/di_effect_data/test_metadata_step_semantics.py](../../../../tests/unit/di_effect_data/test_metadata_step_semantics.py)
