# Full Surface Scan Defaults

## Date

2026-03-08

---

## Summary

- Switched `include_tests` defaults to `True` in lifecycle/scope scanners
  so unattended runs cover the full framework surface by default.
- Hardened opportunity scope guard to also enforce these default-scope invariants as policy-as-code.
- Tuned lifecycle audit severity for test-fixture detached-spawn literals
  to avoid false high-severity gate failures while preserving signal visibility.
- Removed local float-parsing duplicate in refactor sync and reused
  `di_effect_tooling.workflow.telemetry.parse_float`.

---

## Impacted Modules

- `scripts/maintenance/build_repo_graph_index.py`
- `scripts/maintenance/audit_process_lifecycle.py`
- `scripts/maintenance/sync_refactor_opportunity_tasks.py`
- `scripts/checks/check_no_shims_or_deprecated.py`
- `scripts/checks/check_opportunity_discovery_scope.py`
- `tests/unit/scripts/test_build_repo_graph_index.py`
- `tests/unit/scripts/test_audit_process_lifecycle.py`
- `tests/unit/scripts/test_check_no_shims_or_deprecated.py`
- `tests/unit/scripts/test_check_opportunity_discovery_scope.py`

---

## Spec Delta

- Default scanning scope now includes `tests/` for:
  - repo graph indexing
  - process lifecycle audit
  - shim/deprecated marker checks
- Scope policy gate now validates both:
  - discovery coverage over `packages/scripts/tools/examples/tests`
  - default `include_tests=True` invariants for scope-critical scripts

---

## Risks

- None.

---

## Validation

- `python -m ruff check` (impacted scripts/tests)
- `python -m pytest --no-cov`
  - `tests/unit/scripts/test_audit_process_lifecycle.py`
  - `tests/unit/scripts/test_build_repo_graph_index.py`
  - `tests/unit/scripts/test_check_no_shims_or_deprecated.py`
  - `tests/unit/scripts/test_check_opportunity_discovery_scope.py`
- `python -m scripts.run.run_policy --mode full`
- `DI_EFFECT_MODULE_LAYOUT_FULL=1 python scripts/checks/check_module_layout.py`

---

## Migration Notes

- None.
