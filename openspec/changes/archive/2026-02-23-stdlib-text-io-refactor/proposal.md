---
id: CHG-20260223-stdlib-text-io-refactor
status: accepted
owner: unassigned
date: 2026-02-23
summary: moved scripts text IO helpers to di_effect_stdlib.io.text.
links:
  spec:
  decision:
ssot_refs: []
---

# Stdlib Text IO Refactor

---

## Summary

- moved scripts text IO helpers to di_effect_stdlib.io.text
- updated script/tool imports and removed scripts/\_shared/\_text_io

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py)
- [$label](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/io/__init__.py)
- `scripts/_shared/_text_io.py` (removed)
- [scripts/\*\*](../../../../scripts)
- [tools/\*\*](../../../../tools)
- [tests/\*\*](../../../../tests)
- [examples/\*\*](../../../../examples)
- [tests/unit/di_effect_stdlib/test_io_text.py](../../../../tests/unit/di_effect_stdlib/test_io_text.py)

---

## Spec Delta

- none

---

## Risks

- none

---

## Validation

- python -m scripts.checks.check_module_layout (DI_EFFECT_MODULE_LAYOUT_FULL=1)

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- use di_effect_stdlib.io.text.read_text/read_text_optional/write_text

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
