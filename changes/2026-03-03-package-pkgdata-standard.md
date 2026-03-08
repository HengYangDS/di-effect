# 2026-03-03 Package `pkgdata` Naming Standard

## Date

2026-03-03

---

## Summary

- Standardized package-scoped static payload directory naming to `pkgdata`.
- Migrated tooling MCP packaged files:
  - `di_effect_tooling.resources.mcp/*` -> `di_effect_tooling.pkgdata.mcp/*`
- Kept `pkgdata` as a pure data directory (no `__init__.py` package markers).
- Updated runtime/template imports to use `di_effect_tooling.pkgdata`.
- Added policy gate `scripts/checks/check_package_data_layout.py` and wired it into:
  - `scripts/run/run_policy.py` (`Check package data layout`)
  - `.pre-commit-config.yaml` (`check-package-data-layout`)


**From Guardrails:**



- For `packages/*/src/di_effect_*/`, directories that carry static payload files
  must use the name `pkgdata`.
- Ambiguous directory names (`resources`, `assets`, `data`, `templates`, `fixtures`)
  are rejected when used as static payload containers.
- `pkgdata` must not carry Python modules (`.py`/`.pyi`) of any kind.
- When `pkgdata` payload exists, package `pyproject.toml` wheel `include` must
  explicitly cover `/src/di_effect_*` module path.


**From Related Updates:**



- Synced JSON allowlist policy and guide tables for new paths and the optional
  `tools/mcp/mcp.gitlab.shared.example.json` overlay example.
- Updated `tools/mcp/README.md` references to new `pkgdata` paths.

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
