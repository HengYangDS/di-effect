# Repository Governance Operating Model: Completeness Appendices (Part 1)

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [Reference Guides Index](README.md)

Back: [Completeness Appendices Index](repo-governance-operating-model-appendices.md)

## Scope

Part 1 includes appendices A-G (config, lint, CI, hooks, pre-commit ids, scripts, packages).

### Appendix A: Policy Config Files (33 repo policy manifests)

- [`.config/tooling/repo/artifacts.toml`](../../../.config/tooling/repo/artifacts.toml)
- [`.config/tooling/repo/cli_framework.toml`](../../../.config/tooling/repo/cli_framework.toml)
- [`.config/tooling/repo/commit_message.toml`](../../../.config/tooling/repo/commit_message.toml)
- [`.config/tooling/repo/compat_capability_authority.toml`](../../../.config/tooling/repo/compat_capability_authority.toml)
- [`.config/tooling/repo/config_layout.toml`](../../../.config/tooling/repo/config_layout.toml)
- [`.config/tooling/repo/diff_coverage.toml`](../../../.config/tooling/repo/diff_coverage.toml)
- [`.config/tooling/repo/doc_anchors.toml`](../../../.config/tooling/repo/doc_anchors.toml)
- [`.config/tooling/repo/doc_format.toml`](../../../.config/tooling/repo/doc_format.toml)
- [`.config/tooling/repo/doc_freshness.toml`](../../../.config/tooling/repo/doc_freshness.toml)
- [`.config/tooling/repo/doc_metrics.toml`](../../../.config/tooling/repo/doc_metrics.toml)
- [`.config/tooling/repo/doc_naming.toml`](../../../.config/tooling/repo/doc_naming.toml)
- [`.config/tooling/repo/doc_native_markdown.toml`](../../../.config/tooling/repo/doc_native_markdown.toml)
- [`.config/tooling/repo/doc_registry.toml`](../../../.config/tooling/repo/doc_registry.toml)
- [`.config/tooling/repo/doc_size.toml`](../../../.config/tooling/repo/doc_size.toml)
- [`.config/tooling/repo/doc_uniqueness.toml`](../../../.config/tooling/repo/doc_uniqueness.toml)
- [`.config/tooling/repo/execution_boundary.toml`](../../../.config/tooling/repo/execution_boundary.toml)
- [`.config/tooling/repo/format_selection.toml`](../../../.config/tooling/repo/format_selection.toml)
- [`.config/tooling/repo/governance_reporting.toml`](../../../.config/tooling/repo/governance_reporting.toml)
- [`.config/tooling/repo/layout.toml`](../../../.config/tooling/repo/layout.toml)
- [`.config/tooling/repo/lint_gates.toml`](../../../.config/tooling/repo/lint_gates.toml)
- [`.config/tooling/repo/noncanonical_artifact_paths.toml`](../../../.config/tooling/repo/noncanonical_artifact_paths.toml)
- [`.config/tooling/repo/optional_dependencies.toml`](../../../.config/tooling/repo/optional_dependencies.toml)
- [`.config/tooling/repo/owners.toml`](../../../.config/tooling/repo/owners.toml)
- [`.config/tooling/repo/package_build_targets.toml`](../../../.config/tooling/repo/package_build_targets.toml)
- [`.config/tooling/repo/package_data_layout.toml`](../../../.config/tooling/repo/package_data_layout.toml)
- [`.config/tooling/repo/package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml)
- [`.config/tooling/repo/pipeline_specs.toml`](../../../.config/tooling/repo/pipeline_specs.toml)
- [`.config/tooling/repo/py36_compat.toml`](../../../.config/tooling/repo/py36_compat.toml)
- [`.config/tooling/repo/resource_rules.toml`](../../../.config/tooling/repo/resource_rules.toml)
- [`.config/tooling/repo/root_artifacts.toml`](../../../.config/tooling/repo/root_artifacts.toml)
- [`.config/tooling/repo/script_literals.toml`](../../../.config/tooling/repo/script_literals.toml)
- [`.config/tooling/repo/section_governance.toml`](../../../.config/tooling/repo/section_governance.toml)
- [`.config/tooling/repo/spec_deltas.toml`](../../../.config/tooling/repo/spec_deltas.toml)

### Appendix B: Lint Config Files ([`.config/lint/README.md`](../../../.config/lint/README.md), 19)

- [`.config/lint/markdown/.markdownlint-cli2.yaml`](../../../.config/lint/markdown/.markdownlint-cli2.yaml)
- [`.config/lint/markdown/mdformat.toml`](../../../.config/lint/markdown/mdformat.toml)
- [`.config/lint/markdown/mermaid.json`](../../../.config/lint/markdown/mermaid.json)
- [`.config/lint/markdown/README.md`](../../../.config/lint/markdown/README.md)
- [`.config/lint/prose/codespell.ini`](../../../.config/lint/prose/codespell.ini)
- [`.config/lint/prose/README.md`](../../../.config/lint/prose/README.md)
- [`.config/lint/prose/vale.ini`](../../../.config/lint/prose/vale.ini)
- [`.config/lint/python/bandit.toml`](../../../.config/lint/python/bandit.toml)
- [`.config/lint/python/docstr-coverage-strict.yaml`](../../../.config/lint/python/docstr-coverage-strict.yaml)
- [`.config/lint/python/docstr-coverage.yaml`](../../../.config/lint/python/docstr-coverage.yaml)
- [`.config/lint/python/import-linter.ini`](../../../.config/lint/python/import-linter.ini)
- [`.config/lint/python/README.md`](../../../.config/lint/python/README.md)
- [`.config/lint/README.md`](../../../.config/lint/README.md)
- [`.config/lint/toml/format-style.toml`](../../../.config/lint/toml/format-style.toml)
- [`.config/lint/toml/README.md`](../../../.config/lint/toml/README.md)
- [`.config/lint/toml/taplo.toml`](../../../.config/lint/toml/taplo.toml)
- [`.config/lint/yaml/README.md`](../../../.config/lint/yaml/README.md)
- [`.config/lint/yaml/spectral.yaml`](../../../.config/lint/yaml/spectral.yaml)
- [`.config/lint/yaml/yamllint.yaml`](../../../.config/lint/yaml/yamllint.yaml)

### Appendix C: CI Config and Templates ([`.config/ci/README.md`](../../../.config/ci/README.md), 11)

- [`.config/ci/act.local.matrix.yml`](../../../.config/ci/act.local.matrix.yml)
- [`.config/ci/act.local.yml`](../../../.config/ci/act.local.yml)
- [`.config/ci/cross-platform-compat.toml`](../../../.config/ci/cross-platform-compat.toml)
- [`.config/ci/github-actions.yml.template`](../../../.config/ci/github-actions.yml.template)
- [`.config/ci/gitlab-ci.local.matrix.yml`](../../../.config/ci/gitlab-ci.local.matrix.yml)
- [`.config/ci/gitlab-ci.local.yml`](../../../.config/ci/gitlab-ci.local.yml)
- [`.config/ci/gitlab-ci.yml.template`](../../../.config/ci/gitlab-ci.yml.template)
- [`.config/ci/justfile-ci.py.template`](../../../.config/ci/justfile-ci.py.template)
- [`.config/ci/README.md`](../../../.config/ci/README.md)
- [`.config/ci/renovate.json.template`](../../../.config/ci/renovate.json.template)
- [`.config/ci/test-impact-map.toml`](../../../.config/ci/test-impact-map.toml)

### Appendix D: Git Hook Files (`.githooks`, 6)

- [`.githooks/_cleanup_branches.py`](../../../.githooks/_cleanup_branches.py)
- [`.githooks/commit-msg`](../../../.githooks/commit-msg)
- [`.githooks/post-merge`](../../../.githooks/post-merge)
- [`.githooks/post-rewrite`](../../../.githooks/post-rewrite)
- [`.githooks/pre-commit`](../../../.githooks/pre-commit)
- [`.githooks/pre-push`](../../../.githooks/pre-push)

### Appendix E: Pre-commit Hook IDs (52)

- `check-added-large-files`
- `fix-byte-order-marker`
- `check-merge-conflict`
- `check-toml`
- `check-yaml`
- `check-json`
- `pretty-format-json`
- `end-of-file-fixer`
- `mixed-line-ending`
- `trailing-whitespace`
- `shfmt`
- `shellcheck`
- `pretty-format-yaml`
- `pretty-format-ini`
- `pretty-format-ini`
- `yamllint`
- `taplo-format`
- `taplo-lint`
- `ruff`
- `ruff-format`
- `nbstripout`
- `check-jsonschema`
- `gitleaks`
- `format-section-governance`
- `check-section-governance`
- `check-execution-boundary`
- `check-ini-syntax`
- `spectral`
- `docformatter`
- `pydoclint`
- `mypy`
- `ty`
- `check-module-layout`
- `check-package-data-layout`
- `check-visibility-paths`
- `check-config-layout`
- `check-spec-deltas`
- `check-script-literals`
- `check-cross-platform-compat`
- `check-ci-template-consistency`
- `check-format-selection`
- `run-compliance-report`
- `ide-settings-check`
- `run-package-metadata-policy`
- `check-typevar-imports`
- `check-adr-code-links`
- `normalize-markdown-eof`
- `normalize-markdown-thematic-breaks`
- `codespell`
- `vale`
- `doc-checks-fast`
- `check-doc-metrics`

### Appendix F: Script Inventory ([`scripts/`](../../../scripts/README.md), excluding `__pycache__`, 225)

| Domain        | File Count |
| ------------- | ---------: |
| `README.md`   |          1 |
| `__init__.py` |          1 |
| `_internal`   |          3 |
| `benchmarks`  |          2 |
| `checks`      |         73 |
| `docs`        |          2 |
| `env`         |          1 |
| `generate`    |         11 |
| `git`         |          3 |
| `lint`        |          1 |
| `maintenance` |         62 |
| `ops`         |          4 |
| `run`         |         48 |
| `smoke`       |          3 |
| `sync`        |         10 |

Full script file list:

- [`scripts/__init__.py`](../../../scripts/__init__.py)
- [`scripts/_internal/__init__.py`](../../../scripts/_internal/__init__.py)
- [`scripts/run/doc_checks_plan.py`](../../../scripts/run/doc_checks_plan.py)
- [`scripts/maintenance/opportunity_engine.py`](../../../scripts/maintenance/opportunity_engine.py)
- [`scripts/benchmarks/baseline.py`](../../../scripts/benchmarks/baseline.py)
- [`scripts/benchmarks/compare.py`](../../../scripts/benchmarks/compare.py)
- [`scripts/checks/check_adr_code_links.py`](../../../scripts/checks/check_adr_code_links.py)
- [`scripts/checks/check_adr_metadata.py`](../../../scripts/checks/check_adr_metadata.py)
- [`scripts/checks/check_bom.py`](../../../scripts/checks/check_bom.py)
- [`scripts/checks/check_ci_template_consistency.py`](../../../scripts/checks/check_ci_template_consistency.py)
- [`scripts/checks/check_cli_completions.py`](../../../scripts/checks/check_cli_completions.py)
- [`scripts/checks/check_cli_config.py`](../../../scripts/checks/check_cli_config.py)
- [`scripts/checks/check_cli_framework.py`](../../../scripts/checks/check_cli_framework.py)
- [`scripts/checks/check_cli_smoke.py`](../../../scripts/checks/check_cli_smoke.py)
- [`scripts/checks/check_commit_messages.py`](../../../scripts/checks/check_commit_messages.py)
- [`scripts/checks/check_compat_imports.py`](../../../scripts/checks/check_compat_imports.py)
- [`scripts/checks/check_compat_public_api.py`](../../../scripts/checks/check_compat_public_api.py)
- [`scripts/checks/check_config_layout.py`](../../../scripts/checks/check_config_layout.py)
- [`scripts/checks/check_cross_platform_compat.py`](../../../scripts/checks/check_cross_platform_compat.py)
- [`scripts/checks/check_dependency_consistency.py`](../../../scripts/checks/check_dependency_consistency.py)
- [`scripts/checks/check_dependency_floor.py`](../../../scripts/checks/check_dependency_floor.py)
- [`scripts/checks/check_diff_coverage.py`](../../../scripts/checks/check_diff_coverage.py)
- [`scripts/checks/check_doc_anchors.py`](../../../scripts/checks/check_doc_anchors.py)
- [`scripts/checks/check_doc_contracts.py`](../../../scripts/checks/check_doc_contracts.py)
- [`scripts/checks/check_doc_format.py`](../../../scripts/checks/check_doc_format.py)
- [`scripts/checks/check_doc_freshness.py`](../../../scripts/checks/check_doc_freshness.py)
- [`scripts/checks/check_doc_metrics.py`](../../../scripts/checks/check_doc_metrics.py)
- [`scripts/checks/check_doc_modules.py`](../../../scripts/checks/check_doc_modules.py)
- [`scripts/checks/check_doc_naming.py`](../../../scripts/checks/check_doc_naming.py)
- [`scripts/checks/check_doc_native_markdown.py`](../../../scripts/checks/check_doc_native_markdown.py)
- [`scripts/checks/check_doc_registry.py`](../../../scripts/checks/check_doc_registry.py)
- [`scripts/checks/check_doc_size.py`](../../../scripts/checks/check_doc_size.py)
- [`scripts/checks/check_doc_uniqueness.py`](../../../scripts/checks/check_doc_uniqueness.py)
- [`scripts/checks/check_execution_boundary.py`](../../../scripts/checks/check_execution_boundary.py)
- [`scripts/checks/check_format_selection.py`](../../../scripts/checks/check_format_selection.py)
- [`scripts/checks/check_format_template_schema.py`](../../../scripts/checks/check_format_template_schema.py)
- [`scripts/checks/check_guidelines_links.py`](../../../scripts/checks/check_guidelines_links.py)
- [`scripts/checks/check_ini_syntax.py`](../../../scripts/checks/check_ini_syntax.py)
- [`scripts/checks/check_import_boundary_contracts.py`](../../../scripts/checks/check_import_boundary_contracts.py)
- [`scripts/checks/check_internal_imports.py`](../../../scripts/checks/check_internal_imports.py)
- [`scripts/checks/check_package_import_contracts.py`](../../../scripts/checks/check_package_import_contracts.py)
- [`scripts/checks/check_lock_platform_markers.py`](../../../scripts/checks/check_lock_platform_markers.py)
- [`scripts/checks/check_markdown_format.py`](../../../scripts/checks/check_markdown_format.py)
- [`scripts/checks/check_markdown_line_breaks.py`](../../../scripts/checks/check_markdown_line_breaks.py)
- [`scripts/checks/check_markdown_lint.py`](../../../scripts/checks/check_markdown_lint.py)
- [`scripts/checks/check_markdown_structure.py`](../../../scripts/checks/check_markdown_structure.py)
- [`scripts/checks/check_mcp_render_contract.py`](../../../scripts/checks/check_mcp_render_contract.py)
- [`scripts/checks/check_mermaid_label_len.py`](../../../scripts/checks/check_mermaid_label_len.py)
- [`scripts/checks/check_mermaid_render.py`](../../../scripts/checks/check_mermaid_render.py)
- [`scripts/checks/check_module_dependency_contracts.py`](../../../scripts/checks/check_module_dependency_contracts.py)
- [`scripts/checks/check_module_layout.py`](../../../scripts/checks/check_module_layout.py)
- [`scripts/checks/check_no_cjk.py`](../../../scripts/checks/check_no_cjk.py)
- [`scripts/checks/check_no_shims_or_deprecated.py`](../../../scripts/checks/check_no_shims_or_deprecated.py)
- [`scripts/checks/check_noncanonical_artifact_paths.py`](../../../scripts/checks/check_noncanonical_artifact_paths.py)
- [`scripts/checks/check_optional_dependencies.py`](../../../scripts/checks/check_optional_dependencies.py)
- [`scripts/checks/check_optional_extras.py`](../../../scripts/checks/check_optional_extras.py)
- [`scripts/checks/check_package_build_targets.py`](../../../scripts/checks/check_package_build_targets.py)
- [`scripts/checks/check_package_data_layout.py`](../../../scripts/checks/check_package_data_layout.py)
- [`scripts/checks/check_package_metadata.py`](../../../scripts/checks/check_package_metadata.py)
- [`scripts/checks/check_pipeline_specs.py`](../../../scripts/checks/check_pipeline_specs.py)
- [`scripts/checks/check_plugin_manifest_schema.py`](../../../scripts/checks/check_plugin_manifest_schema.py)
- [`scripts/checks/check_py36_compat.py`](../../../scripts/checks/check_py36_compat.py)
- [`scripts/checks/check_pyproject_layout.py`](../../../scripts/checks/check_pyproject_layout.py)
- [`scripts/checks/check_require_callable.py`](../../../scripts/checks/check_require_callable.py)
- [`scripts/checks/check_resource_schema.py`](../../../scripts/checks/check_resource_schema.py)
- [`scripts/checks/check_resource_script_locations.py`](../../../scripts/checks/check_resource_script_locations.py)
- [`scripts/checks/check_resource_uris.py`](../../../scripts/checks/check_resource_uris.py)
- [`scripts/checks/check_root_artifacts.py`](../../../scripts/checks/check_root_artifacts.py)
- [`scripts/checks/check_script_literals.py`](../../../scripts/checks/check_script_literals.py)
- [`scripts/checks/check_section_governance.py`](../../../scripts/checks/check_section_governance.py)
- [`scripts/checks/check_section_headers.py`](../../../scripts/checks/check_section_headers.py)
- [`scripts/checks/check_spec_deltas.py`](../../../scripts/checks/check_spec_deltas.py)
- [`scripts/checks/check_ssot_metadata.py`](../../../scripts/checks/check_ssot_metadata.py)
- [`scripts/checks/check_superseded_adr_refs.py`](../../../scripts/checks/check_superseded_adr_refs.py)
- [`scripts/checks/check_test_layout.py`](../../../scripts/checks/check_test_layout.py)
- [`scripts/checks/check_assembly_dependency_contracts.py`](../../../scripts/checks/check_assembly_dependency_contracts.py)
- [`scripts/checks/check_tools_state.py`](../../../scripts/checks/check_tools_state.py)
- [`scripts/checks/check_typevar_imports.py`](../../../scripts/checks/check_typevar_imports.py)
- [`scripts/checks/check_var_layout.py`](../../../scripts/checks/check_var_layout.py)
- [`scripts/checks/check_version_history.py`](../../../scripts/checks/check_version_history.py)
- [`scripts/checks/check_visibility_paths.py`](../../../scripts/checks/check_visibility_paths.py)
- [`scripts/checks/validate_policy_registry.py`](../../../scripts/checks/validate_policy_registry.py)
- [`scripts/docs/generate_ssot_views.py`](../../../scripts/docs/generate_ssot_views.py)
- [`scripts/docs/new_doc.py`](../../../scripts/docs/new_doc.py)
- [`scripts/env/manage_host_env.py`](../../../scripts/env/manage_host_env.py)
- [`scripts/generate/export_policy_registry_json.py`](../../../scripts/generate/export_policy_registry_json.py)
- [`scripts/generate/generate_completions.py`](../../../scripts/generate/generate_completions.py)
- [`scripts/generate/generate_dev_requirements.py`](../../../scripts/generate/generate_dev_requirements.py)
- [`scripts/generate/generate_governance_mapping.py`](../../../scripts/generate/generate_governance_mapping.py)
- [`scripts/generate/generate_optional_requirement_groups.py`](../../../scripts/generate/generate_optional_requirement_groups.py)
- [`scripts/generate/generate_package_requirements.py`](../../../scripts/generate/generate_package_requirements.py)
- [`scripts/generate/generate_policy_appendix.py`](../../../scripts/generate/generate_policy_appendix.py)
- [`scripts/generate/generate_pyproject_layout.py`](../../../scripts/generate/generate_pyproject_layout.py)
- [`scripts/generate/generate_quality_tool_inventory.py`](../../../scripts/generate/generate_quality_tool_inventory.py)
- [`scripts/generate/generate_resource_registry.py`](../../../scripts/generate/generate_resource_registry.py)
- [`scripts/generate/resource_tool.py`](../../../scripts/generate/resource_tool.py)
- [`scripts/git/__init__.py`](../../../scripts/git/__init__.py)
- [`scripts/git/fast_forward_master.py`](../../../scripts/git/fast_forward_master.py)
- [`scripts/git/setup.py`](../../../scripts/git/setup.py)
- [`scripts/lint/check_doc_links.py`](../../../scripts/lint/check_doc_links.py)
- [`scripts/maintenance/refactor_ssot_signals.py`](../../../scripts/maintenance/refactor_ssot_signals.py)
- [`scripts/maintenance/refactor_structural_signals.py`](../../../scripts/maintenance/refactor_structural_signals.py)
- [`scripts/maintenance/add_doc_dates.py`](../../../scripts/maintenance/add_doc_dates.py)
- [`scripts/maintenance/audit_process_lifecycle.py`](../../../scripts/maintenance/audit_process_lifecycle.py)
- [`scripts/maintenance/auto_optimize_docs.py`](../../../scripts/maintenance/auto_optimize_docs.py)
- [`scripts/maintenance/autonomous_evolve.py`](../../../scripts/maintenance/autonomous_evolve.py)
- [`scripts/maintenance/autonomy_service_registry.py`](../../../scripts/maintenance/autonomy_service_registry.py)
- [`scripts/maintenance/build_repo_graph_index.py`](../../../scripts/maintenance/build_repo_graph_index.py)
- [`scripts/maintenance/classify_doc_changes.py`](../../../scripts/maintenance/classify_doc_changes.py)
- [`scripts/maintenance/clean_artifacts.py`](../../../scripts/maintenance/clean_artifacts.py)
- [`scripts/maintenance/cleanup_host_runtime_residue.py`](../../../scripts/maintenance/cleanup_host_runtime_residue.py)
- [`scripts/maintenance/diff_compliance_report.py`](../../../scripts/maintenance/diff_compliance_report.py)
- [`scripts/maintenance/discover_refactor_opportunities.py`](../../../scripts/maintenance/discover_refactor_opportunities.py)
- [`scripts/maintenance/discover_skill_opportunities.py`](../../../scripts/maintenance/discover_skill_opportunities.py)
- [`scripts/run/run_markdown_format.py`](../../../scripts/run/run_markdown_format.py)
- [`scripts/maintenance/format_migration_audit.py`](../../../scripts/maintenance/format_migration_audit.py)
- [`scripts/maintenance/generate_abstraction_recommendations.py`](../../../scripts/maintenance/generate_abstraction_recommendations.py)
- [`scripts/maintenance/generate_docs_toctree.py`](../../../scripts/maintenance/generate_docs_toctree.py)
- [`scripts/maintenance/generate_governance_scorecard.py`](../../../scripts/maintenance/generate_governance_scorecard.py)
- [`scripts/maintenance/generate_governance_weekly_report.py`](../../../scripts/maintenance/generate_governance_weekly_report.py)
- [`scripts/maintenance/generate_guidelines_bundle.py`](../../../scripts/maintenance/generate_guidelines_bundle.py)
- [`scripts/maintenance/harden_collaboration.py`](../../../scripts/maintenance/harden_collaboration.py)
- [`scripts/maintenance/heal_mcp_memory_root_pollution.py`](../../../scripts/maintenance/heal_mcp_memory_root_pollution.py)
- [`scripts/maintenance/ingest_external_knowledge.py`](../../../scripts/maintenance/ingest_external_knowledge.py)
- [`scripts/maintenance/maintain_autonomy_memory.py`](../../../scripts/maintenance/maintain_autonomy_memory.py)
- [`scripts/maintenance/manage_autonomy_runtime.py`](../../../scripts/maintenance/manage_autonomy_runtime.py)
- [`scripts/maintenance/manage_autonomy_service.py`](../../../scripts/maintenance/manage_autonomy_service.py)
- [`scripts/maintenance/manage_temporal_runtime.py`](../../../scripts/maintenance/manage_temporal_runtime.py)
- [`scripts/maintenance/manage_temporal_schedules.py`](../../../scripts/maintenance/manage_temporal_schedules.py)
- [`scripts/maintenance/normalize_line_endings.py`](../../../scripts/maintenance/normalize_line_endings.py)
- [`scripts/maintenance/normalize_markdown_compact_metrics.py`](../../../scripts/maintenance/normalize_markdown_compact_metrics.py)
- [`scripts/maintenance/normalize_markdown_eof.py`](../../../scripts/maintenance/normalize_markdown_eof.py)
- [`scripts/maintenance/normalize_markdown_reference_breaks.py`](../../../scripts/maintenance/normalize_markdown_reference_breaks.py)
- [`scripts/maintenance/normalize_markdown_thematic_breaks.py`](../../../scripts/maintenance/normalize_markdown_thematic_breaks.py)
- [`scripts/maintenance/normalize_mermaid_inline_renderer.py`](../../../scripts/maintenance/normalize_mermaid_inline_renderer.py)
- [`scripts/maintenance/normalize_mermaid_long_labels.py`](../../../scripts/maintenance/normalize_mermaid_long_labels.py)
- [`scripts/maintenance/normalize_mermaid_spacing.py`](../../../scripts/maintenance/normalize_mermaid_spacing.py)
- [`scripts/maintenance/normalize_module_layout.py`](../../../scripts/maintenance/normalize_module_layout.py)
- [`scripts/maintenance/normalize_tools_state.py`](../../../scripts/maintenance/normalize_tools_state.py)
- [`scripts/maintenance/normalize_var_layout.py`](../../../scripts/maintenance/normalize_var_layout.py)
- [`scripts/maintenance/process_lifecycle.py`](../../../scripts/maintenance/process_lifecycle.py)
- [`scripts/maintenance/rebalance_docs.py`](../../../scripts/maintenance/rebalance_docs.py)
- [`scripts/maintenance/record_quality_trends.py`](../../../scripts/maintenance/record_quality_trends.py)
- [`scripts/maintenance/run_destructive_refactor_lane.py`](../../../scripts/maintenance/run_destructive_refactor_lane.py)
- [`scripts/maintenance/run_diff_validation.py`](../../../scripts/maintenance/run_diff_validation.py)
- [`scripts/maintenance/run_autonomy_full_rollout.py`](../../../scripts/maintenance/run_autonomy_full_rollout.py)
- [`scripts/maintenance/run_autonomy_foundation_rollout.py`](../../../scripts/maintenance/run_autonomy_foundation_rollout.py)
- [`scripts/maintenance/run_single_agent_orchestrator.py`](../../../scripts/maintenance/run_single_agent_orchestrator.py)
- [`scripts/maintenance/run_temporal_worker.py`](../../../scripts/maintenance/run_temporal_worker.py)
- [`scripts/maintenance/scaffold_creative_mode.py`](../../../scripts/maintenance/scaffold_creative_mode.py)
- [`scripts/maintenance/scaffold_format_templates.py`](../../../scripts/maintenance/scaffold_format_templates.py)
- [`scripts/maintenance/scaffold_section_headers.py`](../../../scripts/maintenance/scaffold_section_headers.py)
- [`scripts/maintenance/scan_placeholders.py`](../../../scripts/maintenance/scan_placeholders.py)
- [`scripts/maintenance/style_opportunity_autopilot.py`](../../../scripts/maintenance/style_opportunity_autopilot.py)
- [`scripts/maintenance/summarize_assumptions.py`](../../../scripts/maintenance/summarize_assumptions.py)
- [`scripts/maintenance/sync_refactor_opportunity_tasks.py`](../../../scripts/maintenance/sync_refactor_opportunity_tasks.py)
- [`scripts/maintenance/sync_skill_evolution_tasks.py`](../../../scripts/maintenance/sync_skill_evolution_tasks.py)
- [`scripts/maintenance/tune_skill_opportunity_weights.py`](../../../scripts/maintenance/tune_skill_opportunity_weights.py)
- [`scripts/maintenance/tune_skill_sync_policy.py`](../../../scripts/maintenance/tune_skill_sync_policy.py)
- [`scripts/maintenance/update_doc_auto_blocks.py`](../../../scripts/maintenance/update_doc_auto_blocks.py)
- [`scripts/ops/_airflow_cleanup_container.py`](../../../scripts/ops/_airflow_cleanup_container.py)
- [`scripts/ops/airflow_ops.py`](../../../scripts/ops/airflow_ops.py)
- [`scripts/ops/cleanup_mcp_memory_processes.py`](../../../scripts/ops/cleanup_mcp_memory_processes.py)
- [`scripts/ops/mcp_dev_check.py`](../../../scripts/ops/mcp_dev_check.py)
- [`scripts/README.md`](../../../scripts/README.md)
- [`scripts/run/run_act.py`](../../../scripts/run/run_act.py)
- [`scripts/run/run_agentic_mermaid_ci_gate.py`](../../../scripts/run/run_agentic_mermaid_ci_gate.py)
- [`scripts/run/run_agentic_mermaid_pipeline.py`](../../../scripts/run/run_agentic_mermaid_pipeline.py)
- [`scripts/run/run_agentic_workflow.py`](../../../scripts/run/run_agentic_workflow.py)
- [`scripts/run/run_architecture_graphs.py`](../../../scripts/run/run_architecture_graphs.py)
- [`scripts/run/run_bandit.py`](../../../scripts/run/run_bandit.py)
- [`scripts/run/run_benchmarks.py`](../../../scripts/run/run_benchmarks.py)
- [`scripts/run/run_changed_tests.py`](../../../scripts/run/run_changed_tests.py)
- [`scripts/run/run_ci_emulators.py`](../../../scripts/run/run_ci_emulators.py)
- [`scripts/run/run_ci_pipeline.py`](../../../scripts/run/run_ci_pipeline.py)
- [`scripts/run/run_compliance_report.py`](../../../scripts/run/run_compliance_report.py)
- [`scripts/run/run_daily_snapshots.py`](../../../scripts/run/run_daily_snapshots.py)
- [`scripts/run/run_data_platform_examples.py`](../../../scripts/run/run_data_platform_examples.py)
- [`scripts/run/run_data_platform_golden_path.py`](../../../scripts/run/run_data_platform_golden_path.py)
- [`scripts/run/run_diagram_design_workflow.py`](../../../scripts/run/run_diagram_design_workflow.py)
- [`scripts/run/run_doc_checks.py`](../../../scripts/run/run_doc_checks.py)
- [`scripts/run/run_doc_checks_fast.py`](../../../scripts/run/run_doc_checks_fast.py)
- [`scripts/run/run_docformatter.py`](../../../scripts/run/run_docformatter.py)
- [`scripts/run/run_docos_rollout.py`](../../../scripts/run/run_docos_rollout.py)
- [`scripts/run/run_docs.py`](../../../scripts/run/run_docs.py)
- [`scripts/run/run_docstr_coverage.py`](../../../scripts/run/run_docstr_coverage.py)
- [`scripts/run/run_examples.py`](../../../scripts/run/run_examples.py)
- [`scripts/run/run_gitlab_ci_local.py`](../../../scripts/run/run_gitlab_ci_local.py)
- [`scripts/run/run_gitleaks_local.py`](../../../scripts/run/run_gitleaks_local.py)
- [`scripts/run/run_grimp.py`](../../../scripts/run/run_grimp.py)
- [`scripts/run/run_ide_apply.py`](../../../scripts/run/run_ide_apply.py)
- [`scripts/run/run_import_linter.py`](../../../scripts/run/run_import_linter.py)
- [`scripts/run/run_integration_stack.py`](../../../scripts/run/run_integration_stack.py)
- [`scripts/run/run_integration_suite.py`](../../../scripts/run/run_integration_suite.py)
- [`scripts/run/run_markdown_format.py`](../../../scripts/run/run_markdown_format.py)
- [`scripts/run/run_matrix_tests.py`](../../../scripts/run/run_matrix_tests.py)
- [`scripts/run/run_mcp_inspector.py`](../../../scripts/run/run_mcp_inspector.py)
- [`scripts/run/run_mermaid_layout_compare.py`](../../../scripts/run/run_mermaid_layout_compare.py)
- [`scripts/run/run_mermaid_render.py`](../../../scripts/run/run_mermaid_render.py)
- [`scripts/run/run_mutation_tests.py`](../../../scripts/run/run_mutation_tests.py)
- [`scripts/run/run_mypy.py`](../../../scripts/run/run_mypy.py)
- [`scripts/run/run_pip_audit.py`](../../../scripts/run/run_pip_audit.py)
- [`scripts/run/run_policy.py`](../../../scripts/run/run_policy.py)
- [`scripts/run/run_public_api_inventory.py`](../../../scripts/run/run_public_api_inventory.py)
- [`scripts/run/run_pyan.py`](../../../scripts/run/run_pyan.py)
- [`scripts/run/run_pydeps.py`](../../../scripts/run/run_pydeps.py)
- [`scripts/run/run_pydoclint.py`](../../../scripts/run/run_pydoclint.py)
- [`scripts/run/run_pyreverse.py`](../../../scripts/run/run_pyreverse.py)
- [`scripts/run/run_tests.py`](../../../scripts/run/run_tests.py)
- [`scripts/run/run_tox_docker_matrix.py`](../../../scripts/run/run_tox_docker_matrix.py)
- [`scripts/run/run_ty.py`](../../../scripts/run/run_ty.py)
- [`scripts/run/run_vale.py`](../../../scripts/run/run_vale.py)
- [`scripts/run/run_wsgi_service.py`](../../../scripts/run/run_wsgi_service.py)
- [`scripts/smoke/smoke_artifact_hygiene.py`](../../../scripts/smoke/smoke_artifact_hygiene.py)
- [`scripts/smoke/smoke_connectors.py`](../../../scripts/smoke/smoke_connectors.py)
- [`scripts/smoke/smoke_dataframe_io.py`](../../../scripts/smoke/smoke_dataframe_io.py)
- [`scripts/sync/sync_ci_templates.py`](../../../scripts/sync/sync_ci_templates.py)
- [`scripts/sync/sync_cli_inventory.py`](../../../scripts/sync/sync_cli_inventory.py)
- [`scripts/sync/sync_format_selection_guide.py`](../../../scripts/sync/sync_format_selection_guide.py)
- [`scripts/sync/sync_ide_settings.py`](../../../scripts/sync/sync_ide_settings.py)
- [`scripts/sync/sync_mcp_examples.py`](../../../scripts/sync/sync_mcp_examples.py)
- [`scripts/sync/sync_package_build_targets.py`](../../../scripts/sync/sync_package_build_targets.py)
- [`scripts/sync/sync_package_metadata.py`](../../../scripts/sync/sync_package_metadata.py)
- [`scripts/sync/sync_package_metadata_policy.py`](../../../scripts/sync/sync_package_metadata_policy.py)
- [`scripts/sync/sync_tooling_lists.py`](../../../scripts/sync/sync_tooling_lists.py)
- [`scripts/sync/update_design_doc_counts.py`](../../../scripts/sync/update_design_doc_counts.py)

### Appendix G: Package Inventory (31 package README entrypoints)

- [`packages/di-effect-ai/README.md`](../../../packages/di-effect-ai/README.md)
- [`packages/di-effect-core (runtime.invocation.api)/README.md`](../../../packages/di-effect-core (runtime.invocation.api)/README.md)
- [`packages/di-effect-core (runtime.async_)/README.md`](../../../packages/di-effect-core (runtime.async_)/README.md)
- [`packages/di-effect-cli/README.md`](../../../packages/di-effect-cli/README.md)
- [`packages/di-effect-cloud/README.md`](../../../packages/di-effect-cloud/README.md)
- [`packages/di-effect-stdlib (collections.bidict)/README.md`](../../../packages/di-effect-stdlib (collections.bidict)/README.md)
- [`packages/di-effect-compat/README.md`](../../../packages/di-effect-compat/README.md)
- [`packages/di-effect-core/README.md`](../../../packages/di-effect-core/README.md)
- [`packages/di-effect-data/README.md`](../../../packages/di-effect-data/README.md)
- [`packages/di-effect-data (dataeng)/README.md`](../../../packages/di-effect-data (dataeng)/README.md)
- [`packages/di-effect-data (dataframe)/README.md`](../../../packages/di-effect-data (dataframe)/README.md)
- [`packages/di-effect-db/README.md`](../../../packages/di-effect-db/README.md)
- [`packages/di-effect-data (distributed)/README.md`](../../../packages/di-effect-data (distributed)/README.md)
- [`packages/di-effect-orchestration (events)/README.md`](../../../packages/di-effect-orchestration (events)/README.md)
- [`packages/di-effect-core (collections.fp)/README.md`](../../../packages/di-effect-core (collections.fp)/README.md)
- [`packages/di-effect-governance/README.md`](../../../packages/di-effect-governance/README.md)
- [`packages/di-effect-observability/README.md`](../../../packages/di-effect-observability/README.md)
- [`packages/di-effect-orchestration/README.md`](../../../packages/di-effect-orchestration/README.md)
- [`packages/di-effect-core (dissolved)/README.md`](../../../packages/di-effect-core (dissolved)/README.md)
- [`packages/di-effect-orchestration (reactive)/README.md`](../../../packages/di-effect-orchestration (reactive)/README.md)
- [`packages/di-effect-orchestration (saga)/README.md`](../../../packages/di-effect-orchestration (saga)/README.md)
- [`packages/di-effect-security/README.md`](../../../packages/di-effect-security/README.md)
- [`packages/di-effect-stdlib (serialization)/README.md`](../../../packages/di-effect-stdlib (serialization)/README.md)
- [`packages/di-effect-stdlib/README.md`](../../../packages/di-effect-stdlib/README.md)
- [`packages/di-effect-orchestration (streaming)/README.md`](../../../packages/di-effect-orchestration (streaming)/README.md)
- [`packages/di-effect-stdlib (sys_)/README.md`](../../../packages/di-effect-stdlib (sys_)/README.md)
- [`packages/di-effect-test/README.md`](../../../packages/di-effect-test/README.md)
- [`packages/di-effect-stdlib (text)/README.md`](../../../packages/di-effect-stdlib (text)/README.md)
- [`packages/di-effect-tooling/README.md`](../../../packages/di-effect-tooling/README.md)
- [`packages/di-effect-stdlib (validators)/README.md`](../../../packages/di-effect-stdlib (validators)/README.md)
- [`packages/di-effect-core (runtime.invocation.web)/README.md`](../../../packages/di-effect-core (runtime.invocation.web)/README.md)
