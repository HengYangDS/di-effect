# Optimization Pass (Policy + SQL Builder Coverage)

## Date

2026-02-25

---

## Summary

- Defaulted policy docs/mypy checks to changed-only (non-scheduled runs) with explicit overrides.
- Fixed SQL builder wildcard matching for `table.*` column selectors.
- Expanded SQL builder/SQLite pragma tests to close coverage gaps and validate error paths.
- Hardened Result outcome caching to survive outcome module reloads.
- Added helper-based SQL metadata snippet to the SQL/DolphinDB connector guide.
- Documented policy env coverage changes and CI-disabled status in planning/runbook/perf docs.
- Enabled Sphinx autodoc/numerical docstring support and added portal/API navigation stubs.

---

## Impacted Modules

- `scripts/run/run_policy.py`
- `packages/di-effect-db/src/di_effect_db/sql_builder.py`
- `packages/di-effect-core/src/di_effect_core/result/base.py`
- `packages/di-effect-core/src/di_effect_core/result/outcomes.py`
- `packages/di-effect-core/src/di_effect_core/result/combinators.py`
- `tests/unit/di_effect_db/test_sql_builder.py`
- `tests/unit/di_effect_db/test_sqlite_pragmas.py`
- `docs/ssot/guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB.md`
- `docs/ssot/planning/00/02_SSOT_ALIGNMENT_CHECKLIST.md`
- `docs/ssot/planning/00/05_ECOSYSTEM_PLAN_APPENDIX.md`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`
- `docs/ssot/guides/perf/04_CI_INTEGRATION.md`
- `docs/README.md`
- `docs/conf.py`
- `docs/index.rst`
- `docs/_generated/all_docs.rst`
- `docs/api/index.rst`
- `docs/api/di_effect_core.rst`
- `docs/portal/README.md`

---

## Spec Delta

- None.

---

## Risks

- Policy defaults now scope doc/mypy checks to changed files unless scheduled mode is used.

---

## Validation

- `python -m pre_commit run --all-files`
- `python -m scripts.run.run_policy`
- `python -m scripts.run.run_tests`
