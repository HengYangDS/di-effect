# 2026-03-03 MCP pkgdata Access Helper

## Date

2026-03-03

---

## Summary

- Extracted duplicated MCP package-data loading logic into
  `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/pkgdata_access.py`.
- Unified resource lookup to `files('di_effect_tooling').joinpath('pkgdata', 'mcp', ...)`.
- Updated runtime modules to reuse the shared helper:
  - `mcp/runtime/spec.py`
  - `mcp/runtime/templates.py`


**From Tests:**



- Added `tests/unit/di_effect_tooling/test_mcp_pkgdata_access.py`.
- Covered existing-resource read, optional missing behavior, and required missing error.

---

## Impacted Modules

- None.

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- None.

---

## Migration Notes

- None.
