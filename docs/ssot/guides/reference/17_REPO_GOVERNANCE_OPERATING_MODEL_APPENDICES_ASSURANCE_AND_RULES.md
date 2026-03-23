# Repository Governance Operating Model: Completeness Appendices (Part 2)

- **Status**: Active
- **Last Updated**: 2026-03-20
- **Reference map**: [Reference Guides Index](README.md)

Back: [Completeness Appendices Index](17_REPO_GOVERNANCE_OPERATING_MODEL_APPENDICES.md)

---

## Scope

Part 2 includes appendices H-K (tests, runtime policy modules, runbooks, rules).

### Appendix H: Policy-related Tests (32)

- `tests/unit/di_effect_cli/test_run_policy.py`
- `tests/unit/di_effect_core/test_policy.py`
- `tests/unit/di_effect_data/test_policy_resolution.py`
- `tests/unit/di_effect_perf/test_caching_policy.py`
- `tests/unit/di_effect_tooling/test_artifacts_policy.py`
- `tests/unit/di_effect_tooling/test_cli_framework_policy.py`
- `tests/unit/di_effect_tooling/test_commit_message_policy.py`
- `tests/unit/di_effect_tooling/test_compat_imports_policy.py`
- `tests/unit/di_effect_tooling/test_config_layout_policy.py`
- `tests/unit/di_effect_tooling/test_diff_coverage_policy.py`
- `tests/unit/di_effect_tooling/test_doc_format_policy.py`
- `tests/unit/di_effect_tooling/test_doc_freshness_policy.py`
- `tests/unit/di_effect_tooling/test_doc_metrics_policy.py`
- `tests/unit/di_effect_tooling/test_doc_naming_policy.py`
- `tests/unit/di_effect_tooling/test_doc_registry_policy.py`
- `tests/unit/di_effect_tooling/test_doc_size_policy.py`
- `tests/unit/di_effect_tooling/test_doc_uniqueness_policy.py`
- `tests/unit/di_effect_tooling/test_execution_boundary_policy.py`
- `tests/unit/di_effect_tooling/test_governance_reporting_policy.py`
- `tests/unit/di_effect_tooling/test_lint_gate_policy.py`
- `tests/unit/di_effect_tooling/test_noncanonical_artifact_paths_policy.py`
- `tests/unit/di_effect_tooling/test_optional_dependencies_policy.py`
- `tests/unit/di_effect_tooling/test_package_build_targets_policy.py`
- `tests/unit/di_effect_tooling/test_package_data_layout_policy.py`
- `tests/unit/di_effect_tooling/test_pipeline_specs_policy.py`
- `tests/unit/di_effect_tooling/test_policy_loader.py`
- `tests/unit/di_effect_tooling/test_py36_compat_policy.py`
- `tests/unit/di_effect_tooling/test_resource_rules_policy.py`
- `tests/unit/di_effect_tooling/test_root_artifacts_policy.py`
- `tests/unit/di_effect_tooling/test_script_literals_policy.py`
- `tests/unit/di_effect_tooling/test_spec_deltas_policy.py`
- `tests/unit/scripts/test_tune_skill_sync_policy.py`

### Appendix I: Runtime Policy Modules (including loader, 29)

- `packages/di-effect-tooling/src/di_effect_tooling/repo/cli_framework_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/commit_message_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/compat_imports_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/diff_coverage_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_anchors_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_format_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_freshness_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_metrics_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_naming_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_registry_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_size_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_uniqueness_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/execution_boundary_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/governance_reporting_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/noncanonical_artifact_paths_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/optional_dependencies_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_build_targets_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_data_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/pipeline_specs_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/py36_compat_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/resource_rules_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/root_artifacts_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/script_literals_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/spec_deltas_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/artifacts/policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/format/policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/lint/gate_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy_loader.py`

### Appendix J: Governance Runbook Sections (`docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`, 10)

Runbooks are aggregated as section anchors under the canonical runbook registry.

- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md#runbook-environment-setup`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md#runbook-policy--ssot-gates`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md#runbook-tests--docs--quality`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md#runbook-architecture--analysis`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md#runbook-scenarios--ir`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md#runbook-ops--diagnostics`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md#runbook-benchmarks`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md#runbook-maintenance--sync`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md#runbook-justfile--ci`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md#runbook-governance-rollout--closure`

### Appendix K: Rules Inventory (`rules`, 30)

- `rules/agents/AGENTS.md`
- `rules/agents/AUTONOMY.md`
- `rules/agents/COORDINATION.md`
- `rules/guidelines/advanced_topics.md`
- `rules/guidelines/appendices/artifact_paths.md`
- `rules/guidelines/appendices/compatibility_matrix.md`
- `rules/guidelines/appendices/full_decision_matrix_reference.md`
- `rules/guidelines/appendices/glossary.md`
- `rules/guidelines/appendices/operational_flags_and_commands.md`
- `rules/guidelines/appendices/project_example_snippets.md`
- `rules/guidelines/appendices/README.md`
- `rules/guidelines/appendices/ssot_reference_map.md`
- `rules/guidelines/context_rationale.md`
- `rules/guidelines/decision_lookup.md`
- `rules/guidelines/implementation_reference.md`
- `rules/guidelines/metadata.md`
- `rules/guidelines/quality_assurance.md`
- `rules/guidelines/quick_reference.md`
- `rules/guidelines/README.md`
- `rules/guidelines/scope_boundary.md`
- `rules/guidelines.md`
- `rules/lint/baselines/pydoclint-baseline.json`
- `rules/lint/baselines/vale-baseline.json`
- `rules/lint/module_layout.schema.json`
- `rules/lint/README.md`
- `rules/lint/vale/styles/project/Terms.yml`
- `rules/lint/vale/styles/project/Weasel.yml`
- `rules/lint/vale/styles/project_strict/RelativeTime.yml`
- `rules/lint/vale/styles/project_strict/VagueExecution.yml`
- `rules/README.md`
