# Stdlib Text IO Refactor

## Date

2026-02-23

---

## Summary

- moved scripts text IO helpers to di_effect_stdlib.io.text
- updated script/tool imports and removed scripts/\_shared/\_text_io

---

## Impacted Modules

- `packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py`
- `packages/di-effect-stdlib/src/di_effect_stdlib/io/__init__.py`
- `scripts/_shared/_text_io.py` (removed)
- `scripts/**`
- `tools/**`
- `tests/**`
- `examples/**`
- `tests/unit/di_effect_stdlib/test_io_text.py`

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

## Migration Notes

- use di_effect_stdlib.io.text.read_text/read_text_optional/write_text
