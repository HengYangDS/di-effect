# Quality Tooling Inventory

- Generated at (UTC): 2026-03-05T15:48:45Z
- Policy steps: 98
- Policy tools: 93
- Pre-commit hooks: 52
- Pre-commit tools: 50
- just recipes (quality): 79
- just commands (quality): 173
- lint config files: 23
- uncovered check scripts: 11
- uncovered run scripts: 23

---

## Policy Mode Summary

| Mode | Listed Steps | Will Run Steps |
| --- | ---: | ---: |
| local | 89 | 13 |
| full | 95 | 90 |
| scheduled | 95 | 94 |

---

## Policy Steps

| Label | Tool | Will Run Modes | Requires | Command |
| --- | --- | --- | --- | --- |
| Audit process lifecycle governance | `scripts/maintenance/audit_process_lifecycle.py` | `full,scheduled` | `text` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/maintenance/audit_process_lifecycle.py --strict` |
| Check ADR code links | `scripts/checks/check_adr_code_links.py` | `full,scheduled` | `docs_ssot_adr,packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_adr_code_links.py` |
| Check ADR metadata | `scripts/checks/check_adr_metadata.py` | `full,scheduled` | `docs_ssot_adr` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_adr_metadata.py` |
| Check BOM markers and line endings | `scripts/checks/check_bom.py` | `full,scheduled` | `text` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_bom.py` |
| Check Bandit security | `scripts.run.run_bandit` | `scheduled` | `packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe -m scripts.run.run_bandit` |
| Check CI template consistency | `scripts/checks/check_ci_template_consistency.py` | `full,local,scheduled` | `` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_ci_template_consistency.py` |
| Check CJK in SSOT docs | `scripts/checks/check_no_cjk.py` | `full,scheduled` | `docs_ssot_md` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_no_cjk.py` |
| Check CLI completions | `scripts/checks/check_cli_completions.py` | `full,scheduled` | `cli_completions` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_cli_completions.py` |
| Check CLI config wiring | `scripts/checks/check_cli_config.py` | `full,scheduled` | `cli_apps` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_cli_config.py` |
| Check CLI framework | `scripts/checks/check_cli_framework.py` | `full,scheduled` | `cli_apps` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_cli_framework.py` |
| Check CLI inventory | `scripts/sync/sync_cli_inventory.py` | `full,scheduled` | `cli_inventory,docs_ssot` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/sync/sync_cli_inventory.py --check` |
| Check CLI plugins | `di_effect_cli.doctor` | `full,scheduled` | `cli_apps` | `C:\Users\Administrator\.conda\envs\py312\python.exe -m di_effect_cli.doctor doctor plugins --check` |
| Check CLI smoke | `scripts/checks/check_cli_smoke.py` | `full,scheduled` | `cli_smoke` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_cli_smoke.py` |
| Check IDE settings | `scripts/sync/sync_ide_settings.py` | `full,scheduled` | `ide_config,idea` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/sync/sync_ide_settings.py --check --ide-dir .config/ide/pycharm` |
| Check MCP example overlay sync | `scripts/sync/sync_mcp_examples.py` | `full,scheduled` | `cli,packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/sync/sync_mcp_examples.py --check` |
| Check MCP render contract | `scripts/checks/check_mcp_render_contract.py` | `full,local,scheduled` | `` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_mcp_render_contract.py` |
| Check Mermaid label length | `scripts/checks/check_mermaid_label_len.py` | `full,scheduled` | `docs_ssot_md` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_mermaid_label_len.py --root docs/ssot` |
| Check Mermaid render | `scripts/checks/check_mermaid_render.py` | `full,scheduled` | `docs,lint_config` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_mermaid_render.py --root docs` |
| Check Python 3.6 compatibility | `scripts/checks/check_py36_compat.py` | `full,scheduled` | `python` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_py36_compat.py` |
| Check SSOT metadata | `scripts/checks/check_ssot_metadata.py` | `full,scheduled` | `docs_ssot_md` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_ssot_metadata.py` |
| Check TypeVar imports | `scripts/checks/check_typevar_imports.py` | `full,scheduled` | `core` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_typevar_imports.py C:\Users\Administrator\projects\di-effect\packages\di-effect-core\src\di_effect_core` |
| Check compact metric lines | `scripts/maintenance/normalize_markdown_compact_metrics.py` | `full,scheduled` | `markdown` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/maintenance/normalize_markdown_compact_metrics.py --check` |
| Check compat imports | `scripts/checks/check_compat_imports.py` | `full,scheduled` | `packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_compat_imports.py` |
| Check compat public exports | `scripts/checks/check_compat_public_api.py` | `full,scheduled` | `packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_compat_public_api.py` |
| Check compatibility-marker keywords | `scripts/checks/check_no_shims_or_deprecated.py` | `full,scheduled` | `text` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_no_shims_or_deprecated.py --changed-only --base HEAD --head HEAD` |
| Check compliance diff | `scripts/maintenance/diff_compliance_report.py` | `scheduled` | `text` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/maintenance/diff_compliance_report.py --baseline resources/locks/format-compliance.baseline.json --fail-on-new` |
| Check config layout | `scripts/checks/check_config_layout.py` | `full,scheduled` | `config` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_config_layout.py` |
| Check cross-platform compatibility | `scripts/checks/check_cross_platform_compat.py` | `full,local,scheduled` | `` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_cross_platform_compat.py --report-path var/reports/compliance/cross-platform-compat.json` |
| Check dependency consistency | `scripts/checks/check_dependency_consistency.py` | `full,scheduled` | `packages,pyproject` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_dependency_consistency.py` |
| Check dependency floors | `scripts/checks/check_dependency_floor.py` | `full,scheduled` | `requirements` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_dependency_floor.py` |
| Check design doc counts | `scripts/sync/update_design_doc_counts.py` | `full,scheduled` | `docs_ssot_md` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/sync/update_design_doc_counts.py --check` |
| Check dev requirements | `scripts/generate/generate_dev_requirements.py` | `full,scheduled` | `packages,requirements` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/generate/generate_dev_requirements.py --check` |
| Check doc anchors | `scripts/checks/check_doc_anchors.py` | `full,scheduled` | `docs_ssot_md` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_doc_anchors.py` |
| Check doc naming | `scripts/checks/check_doc_naming.py` | `full,scheduled` | `docs_ssot_md` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_doc_naming.py` |
| Check doc placeholders | `scripts/maintenance/scan_placeholders.py` | `full,scheduled` | `docs_ssot_md` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/maintenance/scan_placeholders.py --root docs/ssot` |
| Check doc registry | `scripts/checks/check_doc_registry.py` | `full,scheduled` | `docs_ssot_md` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_doc_registry.py` |
| Check docs toctree | `scripts/maintenance/generate_docs_toctree.py` | `full,scheduled` | `docs` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/maintenance/generate_docs_toctree.py --check` |
| Check docstring coverage | `scripts/run/run_docstr_coverage.py` | `full,scheduled` | `packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/run/run_docstr_coverage.py --docstr-config .config\lint\python\docstr-coverage.yaml` |
| Check format selection (changed, blocking) | `scripts/checks/check_format_selection.py` | `` | `text` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_format_selection.py --changed-only --base HEAD --head HEAD` |
| Check format selection (full, warning) | `scripts/checks/check_format_selection.py` | `full,local,scheduled` | `` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_format_selection.py --warn-only` |
| Check format selection guide allowlist | `scripts/sync/sync_format_selection_guide.py` | `full,scheduled` | `docs_ssot` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/sync/sync_format_selection_guide.py --check` |
| Check format template schema | `scripts/checks/check_format_template_schema.py` | `full,scheduled` | `text` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_format_template_schema.py` |
| Check governance mapping | `scripts/generate/generate_governance_mapping.py` | `full,scheduled` | `text` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/generate/generate_governance_mapping.py --check` |
| Check guidelines links | `scripts/checks/check_guidelines_links.py` | `full,scheduled` | `markdown` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_guidelines_links.py` |
| Check import linter | `scripts.run.run_import_linter` | `full,scheduled` | `packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe -m scripts.run.run_import_linter` |
| Check internal imports | `scripts/checks/check_internal_imports.py` | `full,scheduled` | `packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_internal_imports.py` |
| Check lock platform markers | `scripts/checks/check_lock_platform_markers.py` | `full,scheduled` | `requirements` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_lock_platform_markers.py` |
| Check markdown format | `scripts/checks/check_markdown_format.py` | `full,scheduled` | `lint_config,markdown` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_markdown_format.py` |
| Check markdown format (mdformat) | `scripts.run.run_markdown_format` | `full,scheduled` | `lint_config,markdown` | `C:\Users\Administrator\.conda\envs\py312\python.exe -m scripts.run.run_markdown_format --check --include-ssot` |
| Check markdown line breaks | `scripts/checks/check_markdown_line_breaks.py` | `full,scheduled` | `lint_config,markdown` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_markdown_line_breaks.py` |
| Check markdown lint | `scripts/checks/check_markdown_lint.py` | `full,scheduled` | `lint_config,markdown` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_markdown_lint.py` |
| Check markdown structure | `scripts/checks/check_markdown_structure.py` | `full,scheduled` | `lint_config,markdown` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_markdown_structure.py` |
| Check module layout | `scripts/checks/check_module_layout.py` | `full,scheduled` | `python` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_module_layout.py` |
| Check module layout | `scripts/checks/check_module_layout.py` | `` | `python` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_module_layout.py --changed-only --base HEAD --head HEAD` |
| Check mypy | `scripts/run/run_mypy.py` | `full,scheduled` | `pyproject,python` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/run/run_mypy.py` |
| Check non-canonical artifact paths | `scripts/checks/check_noncanonical_artifact_paths.py` | `full,local,scheduled` | `` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_noncanonical_artifact_paths.py` |
| Check optional dependency usage | `scripts/checks/check_optional_dependencies.py` | `full,scheduled` | `packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_optional_dependencies.py` |
| Check optional extras | `scripts/checks/check_optional_extras.py` | `full,scheduled` | `packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_optional_extras.py` |
| Check optional requirement groups | `scripts/generate/generate_optional_requirement_groups.py` | `full,scheduled` | `packages,pyproject,requirements` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/generate/generate_optional_requirement_groups.py --check` |
| Check package build targets | `scripts/checks/check_package_build_targets.py` | `full,scheduled` | `packages,pyproject` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_package_build_targets.py` |
| Check package data layout | `scripts/checks/check_package_data_layout.py` | `full,scheduled` | `packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_package_data_layout.py` |
| Check package metadata | `scripts/checks/check_package_metadata.py` | `full,scheduled` | `packages,pyproject` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_package_metadata.py` |
| Check package metadata policy tables | `scripts/sync/sync_package_metadata_policy.py` | `full,scheduled` | `docs_ssot,packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/sync/sync_package_metadata_policy.py --check` |
| Check pip-audit security | `scripts.run.run_pip_audit` | `scheduled` | `pyproject,requirements` | `C:\Users\Administrator\.conda\envs\py312\python.exe -m scripts.run.run_pip_audit` |
| Check pipeline specs | `scripts/checks/check_pipeline_specs.py` | `full,scheduled` | `examples,packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_pipeline_specs.py` |
| Check plugin manifest schema | `scripts/checks/check_plugin_manifest_schema.py` | `full,scheduled` | `core` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_plugin_manifest_schema.py` |
| Check private import boundaries | `scripts/checks/check_visibility_paths.py` | `full,scheduled` | `packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_visibility_paths.py` |
| Check private import boundaries | `scripts/checks/check_visibility_paths.py` | `` | `packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_visibility_paths.py --changed-only --base HEAD --head HEAD` |
| Check pydoclint | `scripts/run/run_pydoclint.py` | `full,scheduled` | `packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/run/run_pydoclint.py` |
| Check pyproject layout | `scripts/checks/check_pyproject_layout.py` | `full,scheduled` | `packages,pyproject` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_pyproject_layout.py` |
| Check quality tooling inventory | `scripts/generate/generate_quality_tool_inventory.py` | `full,scheduled` | `policy,text` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/generate/generate_quality_tool_inventory.py --check` |
| Check require_callable usage | `scripts/checks/check_require_callable.py` | `full,scheduled` | `packages` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_require_callable.py` |
| Check resource URIs | `scripts/checks/check_resource_uris.py` | `full,scheduled` | `resources,text` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_resource_uris.py` |
| Check resource registry | `scripts/generate/generate_resource_registry.py` | `full,scheduled` | `resources` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/generate/generate_resource_registry.py --check` |
| Check resource schema | `scripts/checks/check_resource_schema.py` | `full,scheduled` | `resources` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_resource_schema.py` |
| Check resource script locations | `scripts/checks/check_resource_script_locations.py` | `full,scheduled` | `resources,text` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_resource_script_locations.py` |
| Check root artifacts | `scripts/checks/check_root_artifacts.py` | `full,local,scheduled` | `` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_root_artifacts.py` |
| Check ruff format | `ruff` | `full,scheduled` | `pyproject,python` | `C:\Users\Administrator\.conda\envs\py312\python.exe -m ruff format --check packages scripts tests examples tools docs conftest.py sitecustomize.py` |
| Check ruff lint | `ruff` | `full,scheduled` | `pyproject,python` | `C:\Users\Administrator\.conda\envs\py312\python.exe -m ruff check packages scripts tests examples tools docs conftest.py sitecustomize.py` |
| Check script literals | `scripts/checks/check_script_literals.py` | `full,local,scheduled` | `` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_script_literals.py` |
| Check section governance | `scripts/checks/check_section_governance.py` | `local` | `` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_section_governance.py --check --atlas-out var/reports/compliance/section-governance.json --changed-only --base HEAD --head HEAD` |
| Check section governance | `scripts/checks/check_section_governance.py` | `full,scheduled` | `` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_section_governance.py --check --atlas-out var/reports/compliance/section-governance.json --trend-baseline resources/locks/section-governance.baseline.json --fail-on-regression` |
| Check spec deltas | `scripts/checks/check_spec_deltas.py` | `full,local,scheduled` | `` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_spec_deltas.py` |
| Check superseded ADR references | `scripts/checks/check_superseded_adr_refs.py` | `full,scheduled` | `docs_ssot_md` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_superseded_adr_refs.py` |
| Check test layout | `scripts/checks/check_test_layout.py` | `full,local,scheduled` | `` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_test_layout.py` |
| Check tier dependencies | `scripts/checks/check_tier_dependencies.py` | `full,scheduled` | `packages,planning` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_tier_dependencies.py` |
| Check tooling lists | `scripts/sync/sync_tooling_lists.py` | `full,scheduled` | `packages,pyproject` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/sync/sync_tooling_lists.py --check` |
| Check tools state | `scripts/checks/check_tools_state.py` | `full,local,scheduled` | `` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_tools_state.py` |
| Check var layout | `scripts/checks/check_var_layout.py` | `full,local,scheduled` | `` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_var_layout.py` |
| Check version history | `scripts/checks/check_version_history.py` | `full,scheduled` | `docs_ssot_md` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/check_version_history.py` |
| Export policy registry JSON | `scripts/generate/export_policy_registry_json.py` | `full,scheduled` | `policy` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/generate/export_policy_registry_json.py` |
| Generate compliance report | `scripts/run/run_compliance_report.py` | `full,scheduled` | `text` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/run/run_compliance_report.py` |
| Generate format migration audit | `scripts/maintenance/format_migration_audit.py` | `full,scheduled` | `text` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/maintenance/format_migration_audit.py` |
| Generate governance scorecard | `scripts/maintenance/generate_governance_scorecard.py` | `full,scheduled` | `text` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/maintenance/generate_governance_scorecard.py` |
| Generate policy appendix | `scripts/generate/generate_policy_appendix.py` | `full,scheduled` | `docs_ssot,policy` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/generate/generate_policy_appendix.py` |
| Heal MCP memory root pollution | `scripts/maintenance/heal_mcp_memory_root_pollution.py` | `full,local,scheduled` | `` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/maintenance/heal_mcp_memory_root_pollution.py` |
| Run full doc checks | `scripts/run/run_doc_checks.py` | `scheduled` | `docs` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/run/run_doc_checks.py` |
| Validate policy registry | `scripts/checks/validate_policy_registry.py` | `full,scheduled` | `policy` | `C:\Users\Administrator\.conda\envs\py312\python.exe scripts/checks/validate_policy_registry.py` |

---

## Pre-commit Hooks

| Repo | Hook | Tool | Stages | Entry |
| --- | --- | --- | --- | --- |
| https://github.com/ComPWA/taplo-pre-commit | `taplo-format` | `taplo-format` | `` | `` |
| https://github.com/ComPWA/taplo-pre-commit | `taplo-lint` | `taplo-lint` | `` | `` |
| https://github.com/adrienverge/yamllint | `yamllint` | `yamllint` | `` | `` |
| https://github.com/astral-sh/ruff-pre-commit | `ruff` | `ruff` | `` | `` |
| https://github.com/astral-sh/ruff-pre-commit | `ruff-format` | `ruff-format` | `` | `` |
| https://github.com/gitleaks/gitleaks | `gitleaks` | `gitleaks` | `` | `` |
| https://github.com/kynan/nbstripout | `nbstripout` | `nbstripout` | `` | `` |
| https://github.com/macisamuele/language-formatters-pre-commit-hooks | `pretty-format-ini` | `pretty-format-ini` | `` | `` |
| https://github.com/macisamuele/language-formatters-pre-commit-hooks | `pretty-format-ini` | `pretty-format-ini` | `` | `` |
| https://github.com/macisamuele/language-formatters-pre-commit-hooks | `pretty-format-yaml` | `pretty-format-yaml` | `` | `` |
| https://github.com/pre-commit/pre-commit-hooks | `check-added-large-files` | `check-added-large-files` | `` | `` |
| https://github.com/pre-commit/pre-commit-hooks | `check-json` | `check-json` | `` | `` |
| https://github.com/pre-commit/pre-commit-hooks | `check-merge-conflict` | `check-merge-conflict` | `` | `` |
| https://github.com/pre-commit/pre-commit-hooks | `check-toml` | `check-toml` | `` | `` |
| https://github.com/pre-commit/pre-commit-hooks | `check-yaml` | `check-yaml` | `` | `` |
| https://github.com/pre-commit/pre-commit-hooks | `end-of-file-fixer` | `end-of-file-fixer` | `` | `` |
| https://github.com/pre-commit/pre-commit-hooks | `fix-byte-order-marker` | `fix-byte-order-marker` | `` | `` |
| https://github.com/pre-commit/pre-commit-hooks | `mixed-line-ending` | `mixed-line-ending` | `` | `` |
| https://github.com/pre-commit/pre-commit-hooks | `pretty-format-json` | `pretty-format-json` | `` | `` |
| https://github.com/pre-commit/pre-commit-hooks | `trailing-whitespace` | `trailing-whitespace` | `` | `` |
| https://github.com/python-jsonschema/check-jsonschema | `check-jsonschema` | `check-jsonschema` | `` | `` |
| https://github.com/scop/pre-commit-shfmt | `shfmt` | `shfmt` | `` | `` |
| https://github.com/shellcheck-py/shellcheck-py | `shellcheck` | `shellcheck` | `` | `` |
| local | `check-adr-code-links` | `scripts.checks.check_adr_code_links` | `` | `python -m scripts.checks.check_adr_code_links` |
| local | `check-ci-template-consistency` | `scripts.checks.check_ci_template_consistency` | `` | `python -m scripts.checks.check_ci_template_consistency` |
| local | `check-config-layout` | `scripts.checks.check_config_layout` | `` | `python -m scripts.checks.check_config_layout` |
| local | `check-cross-platform-compat` | `scripts.checks.check_cross_platform_compat` | `` | `python -m scripts.checks.check_cross_platform_compat` |
| local | `check-doc-metrics` | `scripts.checks.check_doc_metrics` | `manual` | `python -m scripts.checks.check_doc_metrics` |
| local | `check-execution-boundary` | `scripts.checks.check_execution_boundary` | `` | `python -m scripts.checks.check_execution_boundary` |
| local | `check-format-selection` | `scripts.checks.check_format_selection` | `` | `python -m scripts.checks.check_format_selection` |
| local | `check-ini-syntax` | `scripts.checks.check_ini_syntax` | `` | `python -m scripts.checks.check_ini_syntax` |
| local | `check-module-layout` | `scripts.checks.check_module_layout` | `` | `python -m scripts.checks.check_module_layout --changed-only` |
| local | `check-package-data-layout` | `scripts.checks.check_package_data_layout` | `` | `python -m scripts.checks.check_package_data_layout` |
| local | `check-script-literals` | `scripts.checks.check_script_literals` | `` | `python -m scripts.checks.check_script_literals` |
| local | `check-section-governance` | `scripts.checks.check_section_governance` | `` | `python -m scripts.checks.check_section_governance --check --changed-only` |
| local | `check-spec-deltas` | `scripts.checks.check_spec_deltas` | `` | `python -m scripts.checks.check_spec_deltas` |
| local | `check-typevar-imports` | `scripts.checks.check_typevar_imports` | `` | `python -m scripts.checks.check_typevar_imports` |
| local | `check-visibility-paths` | `scripts.checks.check_visibility_paths` | `` | `python -m scripts.checks.check_visibility_paths --changed-only` |
| local | `codespell` | `codespell_lib` | `` | `python -m codespell_lib --config .config/lint/prose/codespell.ini` |
| local | `doc-checks-fast` | `scripts.run.run_doc_checks_fast` | `` | `python -m scripts.run.run_doc_checks_fast` |
| local | `docformatter` | `scripts.run.run_docformatter` | `` | `python -m scripts.run.run_docformatter` |
| local | `format-section-governance` | `scripts.checks.check_section_governance` | `` | `python -m scripts.checks.check_section_governance --fix --changed-only` |
| local | `ide-settings-check` | `scripts.sync.sync_ide_settings` | `` | `python -m scripts.sync.sync_ide_settings --check --ide-dir .config/ide/pycharm` |
| local | `mypy` | `scripts.run.run_mypy` | `` | `python -m scripts.run.run_mypy --no-daemon` |
| local | `normalize-markdown-eof` | `scripts.maintenance.normalize_markdown_eof` | `` | `python -m scripts.maintenance.normalize_markdown_eof` |
| local | `normalize-markdown-thematic-breaks` | `scripts.maintenance.normalize_markdown_thematic_breaks` | `` | `python -m scripts.maintenance.normalize_markdown_thematic_breaks` |
| local | `pydoclint` | `scripts.run.run_pydoclint` | `` | `python -m scripts.run.run_pydoclint` |
| local | `run-compliance-report` | `scripts.run.run_compliance_report` | `` | `python -m scripts.run.run_compliance_report --check` |
| local | `run-package-metadata-policy` | `scripts.sync.sync_package_metadata_policy` | `` | `python -m scripts.sync.sync_package_metadata_policy --check` |
| local | `spectral` | `npx` | `manual` | `npx --yes @stoplight/spectral-cli@6.15.0 lint` |
| local | `ty` | `scripts.run.run_ty` | `` | `python -m scripts.run.run_ty` |
| local | `vale` | `scripts.run.run_vale` | `` | `python -m scripts.run.run_vale --include-ssot` |

---

## just Quality Recipes

| Recipe | Command | Tool |
| --- | --- | --- |
| `act` | `just docker-gate-up ci-gate` | `just` |
| `act` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_act"` | `scripts.run.run_act` |
| `act-args` | `just docker-gate-up ci-gate` | `just` |
| `act-args` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_act {{ args }}"` | `scripts.run.run_act` |
| `agentic-hardening` | `just docker-gate-up` | `just` |
| `agentic-hardening` | `just docker-gate-exec args="python -m scripts.run.run_agentic_workflow --profile hardening"` | `scripts.run.run_agentic_workflow` |
| `agentic-quick` | `just docker-gate-up` | `just` |
| `agentic-quick` | `just docker-gate-exec args="python -m scripts.run.run_agentic_workflow --profile quick"` | `scripts.run.run_agentic_workflow` |
| `agentic-standard` | `just docker-gate-up` | `just` |
| `agentic-standard` | `just docker-gate-exec args="python -m scripts.run.run_agentic_workflow --profile standard"` | `scripts.run.run_agentic_workflow` |
| `autonomy-doctor` | `python -m scripts.maintenance.manage_autonomy_runtime doctor --runtime auto --require-running --require-healthy --require-orphan-free --require-ci-emulation` | `scripts.maintenance.manage_autonomy_runtime` |
| `autonomy-legacy-check` | `python -m scripts.maintenance.cleanup_legacy_host_runtime --strict` | `scripts.maintenance.cleanup_legacy_host_runtime` |
| `check` |  |  |
| `ci` | `just docker-gate-up ci-gate` | `just` |
| `ci` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_ci_pipeline --mode full"` | `scripts.run.run_ci_pipeline` |
| `ci-autofix` | `just docker-gate-up ci-gate` | `just` |
| `ci-autofix` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_ci_pipeline --mode full --auto-fix-cross-platform"` | `scripts.run.run_ci_pipeline` |
| `ci-autopilot-detect` | `just docker-gate-up ci-gate` | `just` |
| `ci-autopilot-detect` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_ci_pipeline --mode full --auto-fix-cross-platform --auto-discover-refactor-opportunities --auto-discover-skill-opportunities"` | `scripts.run.run_ci_pipeline` |
| `ci-autopilot-sync` | `just docker-gate-up ci-gate` | `just` |
| `ci-autopilot-sync` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_ci_pipeline --mode full --auto-fix-cross-platform --auto-discover-refactor-opportunities --auto-sync-refactor-tasks --auto-discover-skill-opportunities --auto-sync-skill-tasks"` | `scripts.run.run_ci_pipeline` |
| `ci-emulators` | `just docker-gate-up ci-gate` | `just` |
| `ci-emulators` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_ci_emulators --mode both"` | `scripts.run.run_ci_emulators` |
| `ci-emulators-check` | `just docker-gate-up ci-gate` | `just` |
| `ci-emulators-check` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_ci_emulators --mode check"` | `scripts.run.run_ci_emulators` |
| `ci-emulators-github` | `just docker-gate-up ci-gate` | `just` |
| `ci-emulators-github` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_ci_emulators --mode github"` | `scripts.run.run_ci_emulators` |
| `ci-emulators-github-matrix` | `just docker-gate-up ci-gate` | `just` |
| `ci-emulators-github-matrix` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_ci_emulators --mode github --act-workflow .config/ci/act.local.matrix.yml"` | `scripts.run.run_ci_emulators` |
| `ci-emulators-gitlab` | `just docker-gate-up ci-gate` | `just` |
| `ci-emulators-gitlab` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_ci_emulators --mode gitlab"` | `scripts.run.run_ci_emulators` |
| `ci-emulators-gitlab-matrix` | `just docker-gate-up ci-gate` | `just` |
| `ci-emulators-gitlab-matrix` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_ci_emulators --mode gitlab --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml"` | `scripts.run.run_ci_emulators` |
| `ci-emulators-matrix` | `just docker-gate-up ci-gate` | `just` |
| `ci-emulators-matrix` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_ci_emulators --mode both --act-workflow .config/ci/act.local.matrix.yml --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml"` | `scripts.run.run_ci_emulators` |
| `ci-fast` | `just docker-gate-up ci-gate` | `just` |
| `ci-fast` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_ci_pipeline --mode fast"` | `scripts.run.run_ci_pipeline` |
| `ci-strict` | `just docker-gate-up ci-gate` | `just` |
| `ci-strict` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_ci_pipeline --mode full --check-hosted-templates --hosted-templates-require-present"` | `scripts.run.run_ci_pipeline` |
| `ci-templates-check` | `just docker-gate-up` | `just` |
| `ci-templates-check` | `just docker-gate-exec args="python -m scripts.sync.sync_ci_templates --target github,gitlab --check"` | `scripts.sync.sync_ci_templates` |
| `ci-templates-check` | `just docker-gate-exec args="python -m scripts.checks.check_ci_template_consistency"` | `scripts.checks.check_ci_template_consistency` |
| `ci-templates-consistency` | `just docker-gate-up` | `just` |
| `ci-templates-consistency` | `just docker-gate-exec args="python -m scripts.checks.check_ci_template_consistency"` | `scripts.checks.check_ci_template_consistency` |
| `cross-platform-check` | `just docker-gate-up` | `just` |
| `cross-platform-check` | `just docker-gate-exec args="python -m scripts.checks.check_cross_platform_compat"` | `scripts.checks.check_cross_platform_compat` |
| `cross-platform-fix` | `just docker-gate-up` | `just` |
| `cross-platform-fix` | `just docker-gate-exec args="python -m scripts.checks.check_cross_platform_compat --fix"` | `scripts.checks.check_cross_platform_compat` |
| `data-platform` | `just docker-gate-up docs-gate` | `just` |
| `data-platform` | `just docker-gate-exec docs-gate args="python -m scripts.run.run_data_platform_examples"` | `scripts.run.run_data_platform_examples` |
| `doc-checks-fast` | `just docker-gate-up docs-gate` | `just` |
| `doc-checks-fast` | `just docker-gate-exec docs-gate args="python -m scripts.run.run_doc_checks_fast"` | `scripts.run.run_doc_checks_fast` |
| `docker-ci-emulators` | `docker compose -f tools/autonomy/docker-compose.autonomy-dev.yml exec autonomy-runtime autonomy-ci-emulators both` | `docker` |
| `docker-ci-emulators-check` | `docker compose -f tools/autonomy/docker-compose.autonomy-dev.yml exec autonomy-runtime autonomy-ci-emulators check` | `docker` |
| `docker-ci-emulators-github-matrix` | `docker compose -f tools/autonomy/docker-compose.autonomy-dev.yml exec autonomy-runtime autonomy-ci-emulators github --act-workflow .config/ci/act.local.matrix.yml` | `docker` |
| `docker-ci-emulators-gitlab-matrix` | `docker compose -f tools/autonomy/docker-compose.autonomy-dev.yml exec autonomy-runtime autonomy-ci-emulators gitlab --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml` | `docker` |
| `docker-ci-emulators-matrix` | `docker compose -f tools/autonomy/docker-compose.autonomy-dev.yml exec autonomy-runtime autonomy-ci-emulators both --act-workflow .config/ci/act.local.matrix.yml --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml` | `docker` |
| `docker-ci-fast` | `docker compose -f tools/autonomy/docker-compose.autonomy-dev.yml exec autonomy-runtime autonomy-ci-parity fast` | `docker` |
| `docker-ci-full` | `docker compose -f tools/autonomy/docker-compose.autonomy-dev.yml exec autonomy-runtime autonomy-ci-parity full` | `docker` |
| `docker-gate-exec` | `python -c "import shlex, subprocess; svc='{{ service }}'.strip(); raw='{{ args }}'.strip(); svc=svc[8:] if svc.startswith('service=') else svc; svc, raw=('dev-gate', svc[5:]) if (not raw and svc.startswith('args=')) else (svc, raw); raw=raw[5:] if raw.startswith('args=') else raw; svc='dev-gate' if not svc else svc; (_ for _ in ()).throw(SystemExit('Error: docker-gate-exec requires a command string.')) if not raw else None; cmd=['docker','compose','-f','{{ docker_gate_compose_file }}','exec','-T',svc,*shlex.split(raw)]; raise SystemExit(subprocess.call(cmd))"` | `python` |
| `docker-gate-up` | `python -c "import subprocess; base=['docker','compose','-f','{{ docker_gate_compose_file }}']; svc='{{ service }}'; ps=subprocess.run([*base,'ps','--status','running','--services'],check=False,text=True,capture_output=True); running={line.strip() for line in (ps.stdout or '').splitlines() if line.strip()} if ps.returncode==0 else set(); raise SystemExit(0 if svc in running else subprocess.call([*base,'up','-d',svc]))"` | `python` |
| `docs` | `just docker-gate-up docs-gate` | `just` |
| `docs` | `just docker-gate-exec docs-gate args="python -m scripts.run.run_docs"` | `scripts.run.run_docs` |
| `examples` | `just docker-gate-up docs-gate` | `just` |
| `examples` | `just docker-gate-exec docs-gate args="python -m scripts.run.run_examples"` | `scripts.run.run_examples` |
| `format` | `just docker-gate-up` | `just` |
| `format` | `just docker-gate-exec args="python -m scripts.checks.check_section_governance --fix"` | `scripts.checks.check_section_governance` |
| `format` | `just docker-gate-exec args="python -m pre_commit run pretty-format-ini --all-files"` | `pre_commit` |
| `format` | `just docker-gate-exec args="python -m ruff format packages scripts tests examples tools docs conftest.py sitecustomize.py"` | `ruff` |
| `format-check` | `just docker-gate-up` | `just` |
| `format-check` | `just docker-gate-exec args="python -m scripts.checks.check_section_governance --check"` | `scripts.checks.check_section_governance` |
| `format-check` | `just docker-gate-exec args="python -m pre_commit run pretty-format-ini-check --all-files"` | `pre_commit` |
| `format-check` | `just docker-gate-exec args="python -m ruff format --check packages scripts tests examples tools docs conftest.py sitecustomize.py"` | `ruff` |
| `gitlab-ci-local` | `just docker-gate-up ci-gate` | `just` |
| `gitlab-ci-local` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_gitlab_ci_local"` | `scripts.run.run_gitlab_ci_local` |
| `gitlab-ci-local-args` | `just docker-gate-up ci-gate` | `just` |
| `gitlab-ci-local-args` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_gitlab_ci_local {{ args }}"` | `scripts.run.run_gitlab_ci_local` |
| `gitleaks` | `just docker-gate-up security-gate` | `just` |
| `gitleaks` | `just docker-gate-exec security-gate args="python -m scripts.run.run_gitleaks_local"` | `scripts.run.run_gitleaks_local` |
| `governance-mapping` | `just docker-gate-up` | `just` |
| `governance-mapping` | `just docker-gate-exec args="python -m scripts.generate.generate_governance_mapping"` | `scripts.generate.generate_governance_mapping` |
| `governance-scorecard` | `just docker-gate-up` | `just` |
| `governance-scorecard` | `just docker-gate-exec args="python -m scripts.maintenance.generate_governance_scorecard"` | `scripts.maintenance.generate_governance_scorecard` |
| `governance-weekly` | `just docker-gate-up` | `just` |
| `governance-weekly` | `just docker-gate-exec args="python -m scripts.maintenance.generate_governance_weekly_report"` | `scripts.maintenance.generate_governance_weekly_report` |
| `ide-check` | `python -m scripts.sync.sync_ide_settings --check --ide-dir .config/ide/pycharm` | `scripts.sync.sync_ide_settings` |
| `lint` | `just docker-gate-up` | `just` |
| `lint` | `just docker-gate-exec args="python -m scripts.checks.check_execution_boundary"` | `scripts.checks.check_execution_boundary` |
| `lint` | `just docker-gate-exec args="python -m scripts.checks.check_section_governance --check"` | `scripts.checks.check_section_governance` |
| `lint` | `just docker-gate-exec args="python -m scripts.checks.check_ini_syntax"` | `scripts.checks.check_ini_syntax` |
| `lint` | `just docker-gate-exec args="python -m ruff format --check packages scripts tests examples tools docs conftest.py sitecustomize.py"` | `ruff` |
| `lint` | `just docker-gate-exec args="python -m scripts.run.run_mypy"` | `scripts.run.run_mypy` |
| `lint` | `just docker-gate-exec args="python -m scripts.run.run_ty"` | `scripts.run.run_ty` |
| `lint` | `just docker-gate-exec args="python -m ruff check packages scripts tests examples tools docs conftest.py sitecustomize.py"` | `ruff` |
| `lock-optional-pydantic2-governance` | `uv pip compile --python {{ python_default }} --universal --no-strip-markers .config/requirements/requirements-optional-pydantic2-governance.txt -o .config/requirements/requirements-optional-pydantic2-governance.lock` | `uv` |
| `markdown-compact-metrics-check` | `just docker-gate-up` | `just` |
| `markdown-compact-metrics-check` | `just docker-gate-exec args="python -m scripts.maintenance.normalize_markdown_compact_metrics --check docs examples README.md"` | `scripts.maintenance.normalize_markdown_compact_metrics` |
| `matrix` | `just docker-gate-up ci-gate` | `just` |
| `matrix` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_matrix_tests"` | `scripts.run.run_matrix_tests` |
| `optional-install-pydantic2-governance` | `python -c "from pathlib import Path; import subprocess, sys; lock=Path('.config/requirements/requirements-optional-pydantic2-governance.lock'); req=str(lock if lock.is_file() else Path('.config/requirements/requirements-optional-pydantic2-governance.txt')); subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', req])"` | `python` |
| `p0-p13-rollout` | `just p0-p6-rollout` | `just` |
| `p0-p13-rollout` | `just p7-single-agent-planning` | `just` |
| `p0-p13-rollout` | `just p8-runtime-lifecycle-hardening` | `just` |
| `p0-p13-rollout` | `just p9-format-governance` | `just` |
| `p0-p13-rollout` | `just p10-ci-parity-hardening` | `just` |
| `p0-p13-rollout` | `just p11-learning-memory-loop` | `just` |
| `p0-p13-rollout` | `just p12-task-sync-loop` | `just` |
| `p0-p13-rollout` | `just p13-convergence-gate` | `just` |
| `p0-p6-rollout` | `just p0-baseline` | `just` |
| `p0-p6-rollout` | `just p1-opportunity-discovery` | `just` |
| `p0-p6-rollout` | `just p2-destructive-lane-sync` | `just` |
| `p0-p6-rollout` | `just p3-architecture-abstraction` | `just` |
| `p0-p6-rollout` | `just p4-runtime-and-matrix` | `just` |
| `p0-p6-rollout` | `just p5-learning-loop` | `just` |
| `p0-p6-rollout` | `just p6-governance-consistency` | `just` |
| `p2-destructive-lane-sync` | `just docker-gate-up` | `just` |
| `p2-destructive-lane-sync` | `just docker-gate-exec args="python -m scripts.maintenance.sync_refactor_opportunity_tasks --apply"` | `scripts.maintenance.sync_refactor_opportunity_tasks` |
| `p5-learning-loop` | `just docker-gate-up` | `just` |
| `p5-learning-loop` | `just docker-gate-exec args="python -m scripts.maintenance.tune_skill_opportunity_weights --profile unattended"` | `scripts.maintenance.tune_skill_opportunity_weights` |
| `p5-learning-loop` | `just docker-gate-exec args="python -m scripts.maintenance.sync_skill_evolution_tasks --apply"` | `scripts.maintenance.sync_skill_evolution_tasks` |
| `p6-governance-consistency` | `just collab-health` | `just` |
| `p6-governance-consistency` | `just section-scaffold-changed` | `just` |
| `p6-governance-consistency` | `just governance-weekly` | `just` |
| `p6-governance-consistency` | `just governance-scorecard` | `just` |
| `p6-governance-consistency` | `just policy` | `just` |
| `p9-format-governance` | `just docker-gate-up` | `just` |
| `p9-format-governance` | `just docker-gate-exec args="python -m scripts.checks.check_format_selection"` | `scripts.checks.check_format_selection` |
| `p9-format-governance` | `just docker-gate-exec args="python -m scripts.checks.check_section_governance --check"` | `scripts.checks.check_section_governance` |
| `p9-format-governance` | `just docker-gate-exec args="python -m scripts.generate.generate_governance_mapping"` | `scripts.generate.generate_governance_mapping` |
| `p9-format-governance` | `just docker-gate-exec args="python -m scripts.maintenance.generate_governance_scorecard"` | `scripts.maintenance.generate_governance_scorecard` |
| `p9-format-governance` | `just docker-gate-exec args="python -m scripts.checks.check_no_shims_or_deprecated --full-scope"` | `scripts.checks.check_no_shims_or_deprecated` |
| `policy` | `just docker-gate-up` | `just` |
| `policy` | `just docker-gate-exec args="python -m scripts.run.run_policy"` | `scripts.run.run_policy` |
| `precommit-all` | `just docker-gate-up` | `just` |
| `precommit-all` | `just docker-gate-exec args="python -m pre_commit run --all-files --hook-stage manual --color always"` | `pre_commit` |
| `precommit-fast` | `just docker-gate-up` | `just` |
| `precommit-fast` | `just docker-gate-exec args="python -m pre_commit run"` | `pre_commit` |
| `py36-fast` | `just docker-gate-up` | `just` |
| `py36-fast` | `just docker-gate-exec args="python -m scripts.checks.check_py36_compat --changed-only"` | `scripts.checks.check_py36_compat` |
| `refactor-opportunities-sync` | `just docker-gate-up` | `just` |
| `refactor-opportunities-sync` | `just docker-gate-exec args="python -m scripts.maintenance.sync_refactor_opportunity_tasks --apply"` | `scripts.maintenance.sync_refactor_opportunity_tasks` |
| `section-governance-fix` | `just docker-gate-up` | `just` |
| `section-governance-fix` | `just docker-gate-exec args="python -m scripts.checks.check_section_governance --fix --init-missing-sections"` | `scripts.checks.check_section_governance` |
| `style-opportunities` | `just docker-gate-up` | `just` |
| `style-opportunities` | `just docker-gate-exec args="python -m scripts.maintenance.style_opportunity_autopilot --strict"` | `scripts.maintenance.style_opportunity_autopilot` |
| `style-opportunities-apply` | `just docker-gate-up` | `just` |
| `style-opportunities-apply` | `just docker-gate-exec args="python -m scripts.maintenance.style_opportunity_autopilot --apply --strict"` | `scripts.maintenance.style_opportunity_autopilot` |
| `test` | `just docker-gate-up ci-gate` | `just` |
| `test` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_tests"` | `scripts.run.run_tests` |
| `test-allure` | `just docker-gate-up ci-gate` | `just` |
| `test-allure` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_tests --allure --allure-single-file"` | `scripts.run.run_tests` |
| `test-changed` | `just docker-gate-up ci-gate` | `just` |
| `test-changed` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_changed_tests"` | `scripts.run.run_changed_tests` |
| `test-changed-fast` | `just docker-gate-up ci-gate` | `just` |
| `test-changed-fast` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_changed_tests --fast"` | `scripts.run.run_changed_tests` |
| `test-e2e` | `just docker-gate-up ci-gate` | `just` |
| `test-e2e` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_tests --pytest-args tests/e2e"` | `scripts.run.run_tests` |
| `test-fast` | `just docker-gate-up ci-gate` | `just` |
| `test-fast` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_tests --fast"` | `scripts.run.run_tests` |
| `test-integration` | `just docker-gate-up ci-gate` | `just` |
| `test-integration` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_tests --pytest-args tests/integration"` | `scripts.run.run_tests` |
| `test-property` | `just docker-gate-up ci-gate` | `just` |
| `test-property` | `just docker-gate-exec ci-gate args="bash -lc \"DI_EFFECT_PROPERTY_TESTS=1 python -m scripts.run.run_tests --pytest-args tests/property\""` | `scripts.run.run_tests` |
| `test-unit` | `just docker-gate-up ci-gate` | `just` |
| `test-unit` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_tests --pytest-args tests/unit"` | `scripts.run.run_tests` |
| `tox-matrix-docker` | `just docker-gate-up ci-gate` | `just` |
| `tox-matrix-docker` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_tox_docker_matrix"` | `scripts.run.run_tox_docker_matrix` |
| `tox-matrix-docker-args` | `just docker-gate-up ci-gate` | `just` |
| `tox-matrix-docker-args` | `just docker-gate-exec ci-gate args="python -m scripts.run.run_tox_docker_matrix {{ args }}"` | `scripts.run.run_tox_docker_matrix` |
| `ty-check` | `just docker-gate-up` | `just` |
| `ty-check` | `just docker-gate-exec args="python -m scripts.run.run_ty"` | `scripts.run.run_ty` |
| `type-check` | `just docker-gate-up` | `just` |
| `type-check` | `just docker-gate-exec args="python -m scripts.run.run_mypy"` | `scripts.run.run_mypy` |
| `type-check` | `just docker-gate-exec args="python -m scripts.run.run_ty"` | `scripts.run.run_ty` |

---

## Lint Config Files

- `.config/lint/markdown/.markdownlint-cli2-strict.yaml`
- `.config/lint/markdown/.markdownlint-cli2.yaml`
- `.config/lint/markdown/mdformat-strict.toml`
- `.config/lint/markdown/mdformat.toml`
- `.config/lint/markdown/mermaid.json`
- `.config/lint/markdown/README.md`
- `.config/lint/prose/codespell.ini`
- `.config/lint/prose/README.md`
- `.config/lint/prose/vale-strict.ini`
- `.config/lint/prose/vale.ini`
- `.config/lint/python/bandit.toml`
- `.config/lint/python/docstr-coverage-strict.yaml`
- `.config/lint/python/docstr-coverage.yaml`
- `.config/lint/python/import-linter.ini`
- `.config/lint/python/README.md`
- `.config/lint/python/ruff-strict.toml`
- `.config/lint/README.md`
- `.config/lint/toml/format-style.toml`
- `.config/lint/toml/README.md`
- `.config/lint/toml/taplo.toml`
- `.config/lint/yaml/README.md`
- `.config/lint/yaml/spectral.yaml`
- `.config/lint/yaml/yamllint.yaml`

---

## Uncovered Scripts

### checks/
- `scripts/checks/check_commit_messages.py`
- `scripts/checks/check_diff_coverage.py`
- `scripts/checks/check_doc_contracts.py`
- `scripts/checks/check_doc_format.py`
- `scripts/checks/check_doc_freshness.py`
- `scripts/checks/check_doc_modules.py`
- `scripts/checks/check_doc_native_markdown.py`
- `scripts/checks/check_doc_size.py`
- `scripts/checks/check_doc_uniqueness.py`
- `scripts/checks/check_quality_tooling_inventory.py`
- `scripts/checks/check_section_headers.py`

### run/
- `scripts/run/run_agentic_mermaid_ci_gate.py`
- `scripts/run/run_agentic_mermaid_pipeline.py`
- `scripts/run/run_architecture_graphs.py`
- `scripts/run/run_benchmarks.py`
- `scripts/run/run_daily_snapshots.py`
- `scripts/run/run_data_platform_golden_path.py`
- `scripts/run/run_diagram_design_workflow.py`
- `scripts/run/run_docos_rollout.py`
- `scripts/run/run_grimp.py`
- `scripts/run/run_ide_apply.py`
- `scripts/run/run_integration_stack.py`
- `scripts/run/run_integration_suite.py`
- `scripts/run/run_mcp_inspector.py`
- `scripts/run/run_mermaid_layout_compare.py`
- `scripts/run/run_mermaid_render.py`
- `scripts/run/run_mutation_tests.py`
- `scripts/run/run_public_api_inventory.py`
- `scripts/run/run_pyan.py`
- `scripts/run/run_pydeps.py`
- `scripts/run/run_pyreverse.py`
- `scripts/run/run_quality_advisory_audits.py`
- `scripts/run/run_quality_strict_audits.py`
- `scripts/run/run_wsgi_service.py`
