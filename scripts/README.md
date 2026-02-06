# Scripts

Repository automation and validation scripts.

## Run helpers

- `bootstrap_env.py`: print environment bootstrap commands (uv/conda/poetry/pip).
- `clean_artifacts.py`: clean legacy artifacts (root + optional `--include-tools` / `--include-var`).
- `normalize_var_layout.py`: move legacy var/ outputs into the canonical layout.
- `run_examples.py`: core examples (orchestration + pipeline + IO + web).
- `run_data_platform_examples.py`: data platform PoCs (add `--include-e2e` to run the quant daily E2E; use `--env-file` to load integration env).
- `run_tests.py`: unit + integration tests (syncs registry/docs first; reports in `var/reports/tests/`).
- `run_matrix_tests.py`: multi-Python test matrix (3.6-3.13).
- `run_changed_tests.py`: run tests impacted by git diff (includes integration tests when examples change, enables property tests when selected).
- `run_integration_stack.py`: docker-compose integration stack.
- `run_integration_suite.py`: bring up stack + run integration suite.
- `airflow_ops.py`: pause/unpause/trigger/clean Airflow DAG runs via docker compose.
- `run_benchmarks.py`: execute benchmarks.
- `compare_benchmarks.py`: compare benchmark snapshots.
- `run_policy.py`: run all policy gates.
- `run_wsgi_service.py`: run WSGI example service.
- `run_mutation_tests.py`: optional mutation testing (mutmut).

## Checks

- `check_bom.py`: detect UTF-8 BOMs.
- `check_optional_dependencies.py`: verify optional import usage.
- `check_optional_extras.py`: enforce SSOT/MECE for optional dependency groups.
- `check_dependency_consistency.py`: enforce dependency version consistency across packages.
- `check_package_metadata.py`: enforce package metadata consistency (version/requires-python/license).
- `check_py36_compat.py`: check Python 3.6 syntax compatibility.
- `check_typevar_imports.py`: ensure canonical TypeVars are imported from `types.py`.
- `check_tier_dependencies.py`: enforce tier boundaries.
- `check_internal_imports.py`: ensure internal deps are declared.
- `check_doc_anchors.py`: validate doc anchors.
- `check_doc_naming.py`: enforce SSOT doc naming rules.
- `check_doc_registry.py`: validate DOC_REGISTRY coverage and consistency.
- `check_superseded_adr_refs.py`: flag superseded ADR references without annotation.
- `check_mermaid_label_len.py`: lint Mermaid labels for length.
- `check_markdown_line_breaks.py`: flag `<br>`/`</br>`, trailing `\`, and non-bulleted metadata blocks.
- `check_markdown_format.py`: catch unclosed fences and malformed headings.
- `check_pipeline_specs.py`: validate example pipeline specs under strict policy rules.
- `check_compat_imports.py`: validate compat usage.
- `check_diff_coverage.py`: diff coverage gate for changed lines.
- `check_no_cjk.py`: prevent unintended CJK in core files.
- `check_version_history.py`: changelog/version checks.

## Generators + sync

- `generate_optional_requirements.py`: aggregate optional deps.
- `generate_optional_requirement_groups.py`: generate optional base/AI requirement groups.
- `generate_dev_requirements.py`: aggregate dev deps (package dependencies + dev tools).
- `sync_tooling_lists.py`: sync tooling package lists in root pyproject.
- `generate_policy_appendix.py`: rebuild policy appendix.
- `export_policy_registry_json.py`: export registry snapshot.
- `update_design_doc_counts.py`: update design doc line counts.
- `sync_ssot.py`: sync SSOT docs into working docs.

## Smoke helpers (env-gated)

- `smoke_dataframe_io.py`: dataframe IO smoke.
- `smoke_connectors.py`: connector smoke tests.
