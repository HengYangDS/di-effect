# Stdlib Text Sections Refactor

## Date

2026-02-23

---

## Summary

- moved section parsing helpers to di_effect_stdlib.text.sections
- updated scripts to use stdlib text helpers and removed scripts/\_shared/\_text_sections

---

## Impacted Modules

- `packages/di-effect-stdlib/src/di_effect_stdlib/text/sections.py`
- `packages/di-effect-stdlib/src/di_effect_stdlib/text/__init__.py`
- `scripts/_shared/_text_sections.py` (removed)
- `scripts/sync/sync_package_build_targets.py`
- `scripts/sync/sync_package_metadata.py`
- `scripts/sync/sync_tooling_lists.py`
- `tests/unit/di_effect_stdlib/test_text_sections.py`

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

- use di_effect_stdlib.text.sections.find_section/require_section
