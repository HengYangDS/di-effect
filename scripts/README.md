# Scripts

Repository automation and validation scripts.

## Environment + maintenance

- `scripts/env/bootstrap_env.py`: print environment bootstrap commands (uv/conda/poetry/pip).
- `scripts/maintenance/clean_artifacts.py`: clean legacy artifacts (root + optional `--include-tools` / `--include-var`).
- `scripts/maintenance/normalize_var_layout.py`: move legacy var outputs into the canonical layout.

## Run helpers

- `scripts/run/run_examples.py`: core DI + orchestration + pipeline + IO + web examples.
- `scripts/run/run_data_platform_examples.py`: data platform PoCs (add `--include-e2e` to run the quant daily E2E; use `--env-file` to load integration env).
- `scripts/run/run_tests.py`: unit + integration tests (syncs registry/docs first; reports in `var/reports/tests/`).
- `scripts/run/run_matrix_tests.py`: multi-Python test matrix (3.6-3.13).
- `scripts/run/run_changed_tests.py`: run tests impacted by git diff (includes integration tests when examples change, enables property tests when selected).
- `scripts/run/run_integration_stack.py`: docker-compose integration stack.
- `scripts/run/run_integration_suite.py`: bring up stack + run integration suite.
- `scripts/run/run_policy.py`: run all policy gates.
- `scripts/run/run_wsgi_service.py`: run WSGI example service.
- `scripts/run/run_mutation_tests.py`: optional mutation testing (mutmut).

## Ops + benchmarks

- `scripts/ops/airflow_ops.py`: pause/unpause/trigger/clean Airflow DAG runs via docker compose.
- `scripts/benchmarks/run_benchmarks.py`: execute benchmarks.
- `scripts/benchmarks/compare_benchmarks.py`: compare benchmark snapshots.

## Checks

- `scripts/checks/check_bom.py`: detect UTF-8 BOMs.
- `scripts/checks/check_optional_dependencies.py`: verify optional import usage.
- `scripts/checks/check_optional_extras.py`: enforce SSOT/MECE for optional dependency groups.
- `scripts/checks/check_dependency_consistency.py`: enforce dependency version consistency across packages.
- `scripts/checks/check_package_metadata.py`: enforce package metadata consistency (version/requires-python/license).
- `scripts/checks/check_py36_compat.py`: check Python 3.6 syntax compatibility.
- `scripts/checks/check_typevar_imports.py`: ensure canonical TypeVars are imported from `types.py`.
- `scripts/checks/check_tier_dependencies.py`: enforce tier boundaries.
- `scripts/checks/check_internal_imports.py`: ensure internal deps are declared.
- `scripts/checks/check_doc_anchors.py`: validate doc anchors.
- `scripts/checks/check_doc_naming.py`: enforce SSOT doc naming rules.
- `scripts/checks/check_doc_registry.py`: validate DOC_REGISTRY coverage and consistency.
- `scripts/checks/check_superseded_adr_refs.py`: flag superseded ADR references without annotation.
- `scripts/checks/check_mermaid_label_len.py`: lint Mermaid labels for length.
- `scripts/checks/check_markdown_line_breaks.py`: flag `<br>`/`</br>`, trailing `\`, and non-bulleted metadata blocks.
- `scripts/checks/check_markdown_format.py`: catch unclosed fences and malformed headings.
- `scripts/checks/check_legacy_artifact_paths.py`: flag legacy artifact paths in docs.
- `scripts/checks/check_pipeline_specs.py`: validate example pipeline specs under strict policy rules.
- `scripts/checks/check_compat_imports.py`: validate compat usage.
- `scripts/checks/check_diff_coverage.py`: diff coverage gate for changed lines.
- `scripts/checks/check_no_cjk.py`: prevent unintended CJK in core files.
- `scripts/checks/check_version_history.py`: changelog/version checks.
- `scripts/checks/validate_architecture.py`: core architecture validation.
- `scripts/checks/validate_policy_registry.py`: policy registry validation.

## Generators + sync

- `scripts/generate/generate_optional_requirements.py`: aggregate optional deps.
- `scripts/generate/generate_optional_requirement_groups.py`: generate optional base/AI requirement groups.
- `scripts/generate/generate_dev_requirements.py`: aggregate dev deps (package dependencies + dev tools).
- `scripts/generate/generate_policy_appendix.py`: rebuild policy appendix.
- `scripts/generate/export_policy_registry_json.py`: export registry snapshot.
- `scripts/sync/sync_tooling_lists.py`: sync tooling package lists in root pyproject.
- `scripts/sync/update_design_doc_counts.py`: update design doc line counts.
- `scripts/sync/sync_ssot.py`: sync SSOT docs into working docs.

## Smoke helpers (env-gated)

- `scripts/smoke/smoke_dataframe_io.py`: dataframe IO smoke.
- `scripts/smoke/smoke_connectors.py`: connector smoke tests.
