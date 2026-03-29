---
id: CHG-20260225-optimization-pass
status: accepted
owner: unassigned
date: 2026-02-25
summary: Defaulted policy docs/mypy checks to changed-only (non-scheduled runs) with explicit overrides.
links:
  spec:
  decision:
ssot_refs: []
---

# Optimization Pass (Policy + SQL Builder Coverage)

---

## Summary

- Defaulted policy docs/mypy checks to changed-only (non-scheduled runs) with explicit overrides.
- Fixed SQL builder wildcard matching for `table.*` column selectors.
- Expanded SQL builder/SQLite pragma tests to close coverage gaps and validate error paths.
- Hardened Result outcome caching to survive outcome module reloads.
- Clarified `.config` governance and enforced allowed config entries.
- Tightened docstring lint strictness (Google style + style mismatch checks).
- Accelerated pre-commit mypy by scoping to package files and changed inputs.
- Skip dmypy startup for small target sets (configurable threshold) to reduce local policy latency.
- Added Result safe default-exception coverage tests and refreshed testing/perf guidance.
- Refined CLI config/cache checks and docstrings to satisfy lint/format policies.
- Hardened CLI plugin cache coverage and ensured benchmark artifacts are cleaned from repo root.
- Added CLI changed-only gating for smoke/completions and expanded serde/diagnostics coverage.
- Reloaded core coverage modules to capture module-level lines for serde/result/outcomes/exceptions.
- Added helper-based SQL metadata snippet to the SQL/DolphinDB connector guide.
- Added script literal guardrails to prevent deprecated SQL/DDB script path key regressions.
- Added script literal policy gate to block hard-coded SQL/DDB metadata keys and script paths.
- Centralized resource relpath construction and derived registry resolution from resource URIs.
- Removed hard-coded SQL/DDB deprecated path samples in the appendix and tests.
- Removed resource registry path fields to avoid redundant script path storage.
- Documented policy env coverage changes and CI-disabled status in planning/runbook/perf docs.
- Enabled Sphinx autodoc/numerical docstring support and added portal/API navigation stubs.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.pre-commit-config.yaml](../../../../.pre-commit-config.yaml)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [scripts/checks/check_script_literals.py](../../../../scripts/checks/check_script_literals.py)
- [packages/di-effect-stdlib/src/di_effect_stdlib/resources/paths.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/resources/paths.py)
- [$label](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/resources/__init__.py)
- [packages/di-effect-stdlib/src/di_effect_stdlib/resources/resolver.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/resources/resolver.py)
- [packages/di-effect-stdlib/src/di_effect_stdlib/resources/types.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/resources/types.py)
- [resources/registry/resources.json](../../../../resources/registry/resources.json)
- [tests/unit/di_effect_stdlib/test_resources.py](../../../../tests/unit/di_effect_stdlib/test_resources.py)
- [tests/unit/di_effect_data/test_metadata.py](../../../../tests/unit/di_effect_data/test_metadata.py)
- `docs/ssot/guides/data-platform/appendix.md`
- [scripts/checks/check_config_layout.py](../../../../scripts/checks/check_config_layout.py)
- [scripts/checks/check_cli_config.py](../../../../scripts/checks/check_cli_config.py)
- [scripts/checks/check_cli_framework.py](../../../../scripts/checks/check_cli_framework.py)
- [packages/di-effect-cli/src/di_effect_cli/doctor/plugins.py](../../../../packages/di-effect-cli/src/di_effect_cli/doctor/plugins.py)
- [packages/di-effect-db/src/di_effect_db/sql_builder.py](../../../../packages/di-effect-db/src/di_effect_db/sql_builder.py)
- [packages/di-effect-core/src/di_effect_core/result/base.py](../../../../packages/di-effect-core/src/di_effect_core/result/base.py)
- [packages/di-effect-core/src/di_effect_core/result/outcomes.py](../../../../packages/di-effect-core/src/di_effect_core/result/outcomes.py)
- [packages/di-effect-core/src/di_effect_core/result/combinators.py](../../../../packages/di-effect-core/src/di_effect_core/result/combinators.py)
- [tests/unit/di_effect_db/test_sql_builder.py](../../../../tests/unit/di_effect_db/test_sql_builder.py)
- [tests/unit/di_effect_db/test_sqlite_pragmas.py](../../../../tests/unit/di_effect_db/test_sqlite_pragmas.py)
- [tests/unit/di_effect_core/test_result.py](../../../../tests/unit/di_effect_core/test_result.py)
- [.config/README.md](../../../../.config/README.md)
- [.config/ci/README.md](../../../../.config/ci/README.md)
- [.config/env/README.md](../../../../.config/env/README.md)
- [.config/ide/README.md](../../../../.config/ide/README.md)
- [.config/lint/README.md](../../../../.config/lint/README.md)
- [.config/lint/python/README.md](../../../../.config/lint/python/README.md)
- [.config/requirements/README.md](../../../../.config/requirements/README.md)
- [.config/tooling/README.md](../../../../.config/tooling/README.md)
- `docs/ssot/guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB.md`
- `docs/ssot/guides/reference/testing-strategy.md`
- `docs/ssot/planning/00/02-ssot-alignment-checklist.md`
- `docs/ssot/planning/00/05-ecosystem-plan-appendix.md`
- `docs/ssot/guides/reference/runbook-registry.md`
- `docs/ssot/guides/reference/repo-layout.md`
- `docs/ssot/guides/perf/ci-integration.md`
- `docs/ssot/guides/perf/README.md`
- [docs/README.md](../../../../docs/README.md)
- [docs/conf.py](../../../../docs/conf.py)
- [docs/index.rst](../../../../docs/index.rst)
- [docs/\_generated/all_docs.rst](../../../../docs/_generated/all_docs.rst)
- [docs/api/index.rst](../../../../docs/api/index.rst)
- [docs/api/di_effect_core.rst](../../../../docs/api/di_effect_core.rst)
- [docs/portal/README.md](../../../../docs/portal/README.md)
- [pyproject.toml](../../../../pyproject.toml)
- [conftest.py](../../../../conftest.py)
- `tests/unit/di_effect_cli/test_doctor_plugins_helpers.py`
- [tests/unit/di_effect_cli/test_doctor_plugins_command.py](../../../../tests/unit/di_effect_cli/test_doctor_plugins_command.py)
- [tests/unit/di_effect_core/test_diagnostics.py](../../../../tests/unit/di_effect_core/test_diagnostics.py)
- [tests/unit/di_effect_core/test_coverage_reload.py](../../../../tests/unit/di_effect_core/test_coverage_reload.py)
- [tests/unit/di_effect_core/test_serde_exceptions.py](../../../../tests/unit/di_effect_core/test_serde_exceptions.py)

---

## Spec Delta

- None.

---

## Risks

- Policy defaults now scope doc/mypy checks to changed files unless scheduled mode is used.
- Pre-commit mypy now scopes to package files/changes (full mypy remains in RUN-01).
- dmypy is skipped for small target sets unless overridden via `DI_EFFECT_MYPY_DAEMON_MIN_TARGETS`.

---

## Validation

- `python -m pre_commit run --all-files`
- `python -m scripts.run.run_policy`
- `python -m scripts.run.run_tests`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
