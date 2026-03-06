# Repository Governance Operating Model

- **Status**: Active
- **Last Updated**: 2026-03-05
- **Reference map**: [Reference Guides Index](README.md)

Back: [Guides - Reference](README.md)

______________________________________________________________________

## Purpose

Define repository governance from first principles and map each principle to concrete control
surfaces in code, scripts, hooks, CI, and artifacts.

This is a normative operations document. It intentionally avoids a fixed dimension template and
models governance as a system of invariants, control planes, and feedback loops.

Operationally, this document answers three concrete questions:

1. Which files define policy?
1. Which code paths enforce policy?
1. Which reports prove that enforcement happened?

Use this document in two modes:

1. **Decision mode**: read through `First Principles`, `Governance Decision Procedure`, and
   `Change Protocol for Governance Surfaces`.
1. **Audit mode**: read `Control Surface Map`, `Risk Model and Detection`, and the appendices.

______________________________________________________________________

## Non-goals

- This document does not replace product architecture documentation.
- This document does not replace ADR rationale for domain-specific design decisions.
- This document does not prescribe team process outside repository control surfaces.

______________________________________________________________________

## First Principles

1. **Determinism over convenience**: every gate should be reproducible locally and in CI.
1. **Single-source policy**: rules are declared once (TOML) and consumed by code.
1. **Boundary-first execution**: high-impact gates run in controlled runtime boundaries.
1. **Evidence before assertion**: checks emit machine-readable reports and logs.
1. **Progressive strictness**: fast local feedback and stricter scheduled/full lanes coexist.

______________________________________________________________________

## Governance Decision Procedure

For any proposed governance change, apply this sequence without skipping steps:

1. State the invariant the change protects or improves.
1. Place the invariant in declarative policy (`.config/tooling/repo/*.toml`) if possible.
1. Implement one runtime consumer for that policy.
1. Add one enforcing check or orchestration gate.
1. Emit one auditable artifact or report.
1. Add or adjust tests that can fail on regression.

______________________________________________________________________

## System Model

The governance system is implemented as five control planes.

| Plane     | Objective                                  | Primary Sources                                     | Primary Executors                                  | Primary Evidence                                     |
| --------- | ------------------------------------------ | --------------------------------------------------- | -------------------------------------------------- | ---------------------------------------------------- |
| Policy    | Declare enforceable rules once             | `.config/tooling/repo/*.toml`                       | `di_effect_tooling` policy modules + loaders       | policy logs and policy reports                       |
| Execution | Route checks through stable entrypoints    | `justfile`, `scripts/run/*`, `.githooks/*`, CI jobs | local runners + hosted CI runners                  | gate execution traces                                |
| Assurance | Detect defects, drift, and regressions     | lint/test/doc/schema configs                        | `scripts/checks/*`, test runners, pre-commit hooks | test/lint/compliance outputs                         |
| Evidence  | Preserve auditable outputs                 | report/artifact path contracts                      | gate runners and sync scripts                      | `var/reports/*`, `var/artifacts/*`, `var/evidence/*` |
| Evolution | Keep control surfaces consistent over time | templates, registries, sync policies                | `scripts/sync/*`, `scripts/maintenance/*`          | generated registries, drift checks                   |

______________________________________________________________________

## Boundary Contract

### Docker-First Gate Contract

- Local CI orchestration is container-first by design.
- `scripts/run/run_ci_pipeline.py` enforces this contract for developer-triggered local CI runs.
- `.githooks/pre-commit` and `.githooks/pre-push` route gate execution through Docker services.
- `scripts/checks/check_execution_boundary.py` asserts boundary markers in `justfile`, hooks, and
  CI runner code.
- Explicit break-glass path: `DI_EFFECT_ALLOW_HOST_GATES=1`.

### Rationale

- **Parity**: local gate behavior should match CI gate behavior.
- **Stability**: reduce environment-dependent variance from host-only execution.
- **Auditability**: boundary decisions must be machine-checkable, not convention-only.

______________________________________________________________________

## Control Surface Map

| Concern                    | Declarative Source                             | Runtime Consumer               | Enforcer                                                       | Evidence                                        |
| -------------------------- | ---------------------------------------------- | ------------------------------ | -------------------------------------------------------------- | ----------------------------------------------- |
| Execution boundary         | `.config/tooling/repo/execution_boundary.toml` | `execution_boundary_policy.py` | `run_ci_pipeline.py`, git hooks, `check_execution_boundary.py` | gate logs + compliance checks                   |
| Format selection           | `.config/tooling/repo/format_selection.toml`   | `format/policy.py`             | `check_format_selection.py`, formatter hooks                   | `var/reports/compliance/format-compliance.json` |
| Lint modes and scopes      | `.config/tooling/repo/lint_gates.toml`         | `lint/gate_policy.py`          | `run_policy.py`, pre-commit hooks                              | policy logs and reports                         |
| Config/repo shape          | `.config/tooling/repo/config_layout.toml`      | `config_layout_policy.py`      | `check_config_layout.py`                                       | compliance reports                              |
| Package metadata/layout    | `.config/tooling/repo/package_*.toml`          | `*_policy.py` modules          | package checks + sync scripts                                  | policy report and sync outputs                  |
| Docs governance            | `.config/tooling/repo/doc_*.toml`              | doc policy modules             | doc checks and runbooks                                        | docs artifacts and metrics                      |
| Resource governance        | `.config/tooling/repo/resource_rules.toml`     | `resource_rules_policy.py`     | resource checks and generators                                 | resource registry artifacts                     |
| Test and coverage contract | `pyproject.toml`, `tox.ini`                    | test runners                   | `run_tests.py`, tox, CI jobs                                   | junit, coverage, test reports                   |

______________________________________________________________________

## Lifecycle Flows

These loops form an escalation chain: local feedback -> commit/push enforcement -> hosted CI ->
scheduled assurance.

| Loop                      | Trigger                  | Primary Action                                                              | Exit Condition                         | Main Outputs                     |
| ------------------------- | ------------------------ | --------------------------------------------------------------------------- | -------------------------------------- | -------------------------------- |
| Developer inner loop      | local edits              | targeted local checks (`just lint`, `just test`, direct runners)            | local checks pass                      | fast local feedback              |
| Commit gate loop          | `git commit`             | `.githooks/pre-commit` runs containerized gate set                          | all commit-time gates pass             | validated staged changes         |
| Push gate loop            | `git push`               | `.githooks/pre-push` runs fast/full CI pipeline entrypoint                  | push-time gates pass                   | validated branch updates         |
| Hosted CI loop            | PR/MR/push/scheduled job | policy, pre-commit parity, tests, docs/arch tasks                           | job matrix passes                      | reports and CI artifacts         |
| Scheduled governance loop | periodic schedule        | slower and stricter lanes (for example security and benchmark delta checks) | policy threshold and trend checks pass | longitudinal governance evidence |

______________________________________________________________________

## Operating Commands

| Goal                         | Primary Entry                                 | Notes                                               |
| ---------------------------- | --------------------------------------------- | --------------------------------------------------- |
| Full local CI gates          | `just ci`                                     | Containerized full gate orchestration.              |
| Fast local CI gates          | `just ci-fast`                                | Faster policy/test subset for tight loops.          |
| Policy-only evaluation       | `just policy`                                 | Runs `scripts.run.run_policy`.                      |
| Lint and static checks       | `just lint`                                   | Includes boundary and policy-aware checks.          |
| Formatting and format checks | `just format`, `just format-check`            | Python + markdown + config surfaces.                |
| Full tests                   | `just test`                                   | Uses `scripts.run.run_tests` and coverage contract. |
| Changed-scope tests          | `just test-changed`                           | Diff-driven selection with fallback behavior.       |
| Compliance report            | `python -m scripts.run.run_compliance_report` | Format/resource compliance snapshot.                |

Audit commands (to inspect complete step graphs):

- `python -m scripts.run.run_policy --list`
- `python -m scripts.run.run_ci_pipeline --help`
- `python -m scripts.run.run_tests --help`
- `python -m scripts.run.run_changed_tests --help`

______________________________________________________________________

## Snapshot Metrics

- Policy TOML files: 35
- Lint config files: 19
- CI template/config files: 11
- Git hooks: 6
- Pre-commit hook IDs: 52
- Script files (excluding `__pycache__`): 225
- Package directories: 31
- Test files: 372
- Test split: unit=356, integration=8, property=3, e2e=1, benchmarks=4
- Policy-related tests: 32
- Runtime policy modules (including loader): 29

______________________________________________________________________

## Change Protocol for Governance Surfaces

When changing governance behavior, apply this sequence:

1. Update declarative policy first (`.config/tooling/repo/*.toml`) when applicable.
1. Update runtime policy modules or check runners to consume the policy change.
1. Update orchestration surfaces (`justfile`, hooks, CI templates) only after policy/runtime alignment.
1. Add or update tests for both policy logic and boundary enforcement.
1. Regenerate or sync derived artifacts where required (registries, appendices, templates).
1. Run policy and test gates to confirm local/CI parity.

______________________________________________________________________

## Execution Rollout and Closure

The governance program is operationalized through
[Runbook: Governance Rollout + Closure](runbooks/10_GOVERNANCE_ROLLOUT_AND_CLOSURE.md).

Use that runbook as the execution authority for phase-by-phase rollout, evidence requirements, and
hard closure criteria.

No rollout phase is considered complete until the runbook hard closure gate passes with no open
drift, assumption revisit flags, or registry mismatch.

______________________________________________________________________

## Risk Model and Detection

| Failure Mode                 | Typical Cause                       | Detection Surface                        | Recovery Path                                   |
| ---------------------------- | ----------------------------------- | ---------------------------------------- | ----------------------------------------------- |
| Policy drift                 | manual edits in multiple places     | policy checks, registry checks           | centralize in TOML and rerun policy gates       |
| Host/runtime drift           | host-only execution path            | execution boundary checks, hook failures | run through Docker gate or explicit break-glass |
| Template drift               | hosted CI file edited directly      | CI template consistency checks           | regenerate from `.config/ci/*.template`         |
| Artifact drift               | non-canonical outputs in root/tools | root artifact and layout checks          | normalize/clean via maintenance scripts         |
| Incomplete change validation | only partial gates run              | CI failures or policy diff reports       | run `run_ci_pipeline` full mode                 |

______________________________________________________________________

## Completeness Appendices

The appendices below are generated from filesystem inventory for this snapshot.

### Appendix A: Policy Config Files (`.config/tooling/repo`, 35)

- `.config/tooling/repo/artifacts.toml`
- `.config/tooling/repo/cli_framework.toml`
- `.config/tooling/repo/commit_message.toml`
- `.config/tooling/repo/compat_imports.toml`
- `.config/tooling/repo/config_layout.toml`
- `.config/tooling/repo/diff_coverage.toml`
- `.config/tooling/repo/doc_anchors.toml`
- `.config/tooling/repo/doc_format.toml`
- `.config/tooling/repo/doc_freshness.toml`
- `.config/tooling/repo/doc_metrics.toml`
- `.config/tooling/repo/doc_naming.toml`
- `.config/tooling/repo/doc_native_markdown.toml`
- `.config/tooling/repo/doc_registry.toml`
- `.config/tooling/repo/doc_size.toml`
- `.config/tooling/repo/doc_uniqueness.toml`
- `.config/tooling/repo/execution_boundary.toml`
- `.config/tooling/repo/format_exceptions.toml`
- `.config/tooling/repo/format_selection.toml`
- `.config/tooling/repo/governance_reporting.toml`
- `.config/tooling/repo/layout.toml`
- `.config/tooling/repo/lint_gates.toml`
- `.config/tooling/repo/noncanonical_artifact_paths.toml`
- `.config/tooling/repo/optional_dependencies.toml`
- `.config/tooling/repo/owners.toml`
- `.config/tooling/repo/package_build_targets.toml`
- `.config/tooling/repo/package_data_layout.toml`
- `.config/tooling/repo/package_metadata.toml`
- `.config/tooling/repo/pipeline_specs.toml`
- `.config/tooling/repo/py36_compat.toml`
- `.config/tooling/repo/resource_rules.toml`
- `.config/tooling/repo/root_artifacts.toml`
- `.config/tooling/repo/script_literals.toml`
- `.config/tooling/repo/section_governance.toml`
- `.config/tooling/repo/section_governance_exceptions.toml`
- `.config/tooling/repo/spec_deltas.toml`

### Appendix B: Lint Config Files (`.config/lint`, 19)

- `.config/lint/markdown/.markdownlint-cli2.yaml`
- `.config/lint/markdown/mdformat.toml`
- `.config/lint/markdown/mermaid.json`
- `.config/lint/markdown/README.md`
- `.config/lint/prose/codespell.ini`
- `.config/lint/prose/README.md`
- `.config/lint/prose/vale.ini`
- `.config/lint/python/bandit.toml`
- `.config/lint/python/docstr-coverage-strict.yaml`
- `.config/lint/python/docstr-coverage.yaml`
- `.config/lint/python/import-linter.ini`
- `.config/lint/python/README.md`
- `.config/lint/README.md`
- `.config/lint/toml/format-style.toml`
- `.config/lint/toml/README.md`
- `.config/lint/toml/taplo.toml`
- `.config/lint/yaml/README.md`
- `.config/lint/yaml/spectral.yaml`
- `.config/lint/yaml/yamllint.yaml`

### Appendix C: CI Config and Templates (`.config/ci`, 11)

- `.config/ci/act.local.matrix.yml`
- `.config/ci/act.local.yml`
- `.config/ci/cross-platform-compat.toml`
- `.config/ci/github-actions.yml.template`
- `.config/ci/gitlab-ci.local.matrix.yml`
- `.config/ci/gitlab-ci.local.yml`
- `.config/ci/gitlab-ci.yml.template`
- `.config/ci/justfile-ci.py.template`
- `.config/ci/README.md`
- `.config/ci/renovate.json.template`
- `.config/ci/test-impact-map.toml`

### Appendix D: Git Hook Files (`.githooks`, 6)

- `.githooks/_cleanup_branches.py`
- `.githooks/commit-msg`
- `.githooks/post-merge`
- `.githooks/post-rewrite`
- `.githooks/pre-commit`
- `.githooks/pre-push`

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

### Appendix F: Script Inventory (`scripts`, excluding `__pycache__`, 225)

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

- `scripts/__init__.py`
- `scripts/_internal/__init__.py`
- `scripts/_internal/doc_checks.py`
- `scripts/_internal/opportunity_engine.py`
- `scripts/benchmarks/baseline.py`
- `scripts/benchmarks/compare.py`
- `scripts/checks/check_adr_code_links.py`
- `scripts/checks/check_adr_metadata.py`
- `scripts/checks/check_bom.py`
- `scripts/checks/check_ci_template_consistency.py`
- `scripts/checks/check_cli_completions.py`
- `scripts/checks/check_cli_config.py`
- `scripts/checks/check_cli_framework.py`
- `scripts/checks/check_cli_smoke.py`
- `scripts/checks/check_commit_messages.py`
- `scripts/checks/check_compat_imports.py`
- `scripts/checks/check_compat_public_api.py`
- `scripts/checks/check_config_layout.py`
- `scripts/checks/check_cross_platform_compat.py`
- `scripts/checks/check_dependency_consistency.py`
- `scripts/checks/check_dependency_floor.py`
- `scripts/checks/check_diff_coverage.py`
- `scripts/checks/check_doc_anchors.py`
- `scripts/checks/check_doc_contracts.py`
- `scripts/checks/check_doc_format.py`
- `scripts/checks/check_doc_freshness.py`
- `scripts/checks/check_doc_metrics.py`
- `scripts/checks/check_doc_modules.py`
- `scripts/checks/check_doc_naming.py`
- `scripts/checks/check_doc_native_markdown.py`
- `scripts/checks/check_doc_registry.py`
- `scripts/checks/check_doc_size.py`
- `scripts/checks/check_doc_uniqueness.py`
- `scripts/checks/check_execution_boundary.py`
- `scripts/checks/check_format_selection.py`
- `scripts/checks/check_format_template_schema.py`
- `scripts/checks/check_guidelines_links.py`
- `scripts/checks/check_ini_syntax.py`
- `scripts/checks/check_internal_imports.py`
- `scripts/checks/check_lock_platform_markers.py`
- `scripts/checks/check_markdown_format.py`
- `scripts/checks/check_markdown_line_breaks.py`
- `scripts/checks/check_markdown_lint.py`
- `scripts/checks/check_markdown_structure.py`
- `scripts/checks/check_mcp_render_contract.py`
- `scripts/checks/check_mermaid_label_len.py`
- `scripts/checks/check_mermaid_render.py`
- `scripts/checks/check_module_layout.py`
- `scripts/checks/check_no_cjk.py`
- `scripts/checks/check_no_shims_or_deprecated.py`
- `scripts/checks/check_noncanonical_artifact_paths.py`
- `scripts/checks/check_optional_dependencies.py`
- `scripts/checks/check_optional_extras.py`
- `scripts/checks/check_package_build_targets.py`
- `scripts/checks/check_package_data_layout.py`
- `scripts/checks/check_package_metadata.py`
- `scripts/checks/check_pipeline_specs.py`
- `scripts/checks/check_plugin_manifest_schema.py`
- `scripts/checks/check_py36_compat.py`
- `scripts/checks/check_pyproject_layout.py`
- `scripts/checks/check_require_callable.py`
- `scripts/checks/check_resource_schema.py`
- `scripts/checks/check_resource_script_locations.py`
- `scripts/checks/check_resource_uris.py`
- `scripts/checks/check_root_artifacts.py`
- `scripts/checks/check_script_literals.py`
- `scripts/checks/check_section_governance.py`
- `scripts/checks/check_section_headers.py`
- `scripts/checks/check_spec_deltas.py`
- `scripts/checks/check_ssot_metadata.py`
- `scripts/checks/check_superseded_adr_refs.py`
- `scripts/checks/check_test_layout.py`
- `scripts/checks/check_tier_dependencies.py`
- `scripts/checks/check_tools_state.py`
- `scripts/checks/check_typevar_imports.py`
- `scripts/checks/check_var_layout.py`
- `scripts/checks/check_version_history.py`
- `scripts/checks/check_visibility_paths.py`
- `scripts/checks/validate_policy_registry.py`
- `scripts/docs/generate_ssot_views.py`
- `scripts/docs/new_doc.py`
- `scripts/env/bootstrap_env.py`
- `scripts/generate/export_policy_registry_json.py`
- `scripts/generate/generate_completions.py`
- `scripts/generate/generate_dev_requirements.py`
- `scripts/generate/generate_governance_mapping.py`
- `scripts/generate/generate_optional_requirement_groups.py`
- `scripts/generate/generate_package_requirements.py`
- `scripts/generate/generate_policy_appendix.py`
- `scripts/generate/generate_pyproject_layout.py`
- `scripts/generate/generate_quality_tool_inventory.py`
- `scripts/generate/generate_resource_registry.py`
- `scripts/generate/resource_tool.py`
- `scripts/git/__init__.py`
- `scripts/git/fast_forward_master.py`
- `scripts/git/setup.py`
- `scripts/lint/check_doc_links.py`
- `scripts/maintenance/_refactor_ssot_signals.py`
- `scripts/maintenance/_refactor_structural_signals.py`
- `scripts/maintenance/add_doc_dates.py`
- `scripts/maintenance/audit_process_lifecycle.py`
- `scripts/maintenance/auto_optimize_docs.py`
- `scripts/maintenance/autonomous_evolve.py`
- `scripts/maintenance/autonomy_service_registry.py`
- `scripts/maintenance/build_repo_graph_index.py`
- `scripts/maintenance/classify_doc_changes.py`
- `scripts/maintenance/clean_artifacts.py`
- `scripts/maintenance/cleanup_host_runtime_residue.py`
- `scripts/maintenance/diff_compliance_report.py`
- `scripts/maintenance/discover_refactor_opportunities.py`
- `scripts/maintenance/discover_skill_opportunities.py`
- `scripts/maintenance/fix_doc_format.py`
- `scripts/maintenance/format_migration_audit.py`
- `scripts/maintenance/generate_abstraction_recommendations.py`
- `scripts/maintenance/generate_docs_toctree.py`
- `scripts/maintenance/generate_governance_scorecard.py`
- `scripts/maintenance/generate_governance_weekly_report.py`
- `scripts/maintenance/generate_guidelines_bundle.py`
- `scripts/maintenance/harden_collaboration.py`
- `scripts/maintenance/heal_mcp_memory_root_pollution.py`
- `scripts/maintenance/ingest_external_knowledge.py`
- `scripts/maintenance/install_local_scheduler_startup.py`
- `scripts/maintenance/maintain_autonomy_memory.py`
- `scripts/maintenance/manage_autonomy_runtime.py`
- `scripts/maintenance/manage_autonomy_service.py`
- `scripts/maintenance/manage_local_scheduler.py`
- `scripts/maintenance/normalize_line_endings.py`
- `scripts/maintenance/normalize_markdown_compact_metrics.py`
- `scripts/maintenance/normalize_markdown_eof.py`
- `scripts/maintenance/normalize_markdown_reference_breaks.py`
- `scripts/maintenance/normalize_markdown_thematic_breaks.py`
- `scripts/maintenance/normalize_mermaid_inline_renderer.py`
- `scripts/maintenance/normalize_mermaid_long_labels.py`
- `scripts/maintenance/normalize_mermaid_spacing.py`
- `scripts/maintenance/normalize_module_layout.py`
- `scripts/maintenance/normalize_tools_state.py`
- `scripts/maintenance/normalize_var_layout.py`
- `scripts/maintenance/process_lifecycle.py`
- `scripts/maintenance/rebalance_docs.py`
- `scripts/maintenance/record_quality_trends.py`
- `scripts/maintenance/run_autonomous_if_dirty.py`
- `scripts/maintenance/run_destructive_refactor_lane.py`
- `scripts/maintenance/run_diff_validation.py`
- `scripts/maintenance/run_local_scheduler.py`
- `scripts/maintenance/run_p0_p13_rollout.py`
- `scripts/maintenance/run_p0_p6_rollout.py`
- `scripts/maintenance/run_single_agent_orchestrator.py`
- `scripts/maintenance/scaffold_creative_mode.py`
- `scripts/maintenance/scaffold_format_templates.py`
- `scripts/maintenance/scaffold_section_headers.py`
- `scripts/maintenance/scan_placeholders.py`
- `scripts/maintenance/schedule_autonomous_evolve.py`
- `scripts/maintenance/style_opportunity_autopilot.py`
- `scripts/maintenance/summarize_assumptions.py`
- `scripts/maintenance/sync_refactor_opportunity_tasks.py`
- `scripts/maintenance/sync_skill_evolution_tasks.py`
- `scripts/maintenance/tune_skill_opportunity_weights.py`
- `scripts/maintenance/tune_skill_sync_policy.py`
- `scripts/maintenance/update_doc_auto_blocks.py`
- `scripts/ops/_airflow_cleanup_container.py`
- `scripts/ops/airflow_ops.py`
- `scripts/ops/cleanup_mcp_memory_processes.py`
- `scripts/ops/mcp_dev_check.py`
- `scripts/README.md`
- `scripts/run/run_act.py`
- `scripts/run/run_agentic_mermaid_ci_gate.py`
- `scripts/run/run_agentic_mermaid_pipeline.py`
- `scripts/run/run_agentic_workflow.py`
- `scripts/run/run_architecture_graphs.py`
- `scripts/run/run_bandit.py`
- `scripts/run/run_benchmarks.py`
- `scripts/run/run_changed_tests.py`
- `scripts/run/run_ci_emulators.py`
- `scripts/run/run_ci_pipeline.py`
- `scripts/run/run_compliance_report.py`
- `scripts/run/run_daily_snapshots.py`
- `scripts/run/run_data_platform_examples.py`
- `scripts/run/run_data_platform_golden_path.py`
- `scripts/run/run_diagram_design_workflow.py`
- `scripts/run/run_doc_checks.py`
- `scripts/run/run_doc_checks_fast.py`
- `scripts/run/run_docformatter.py`
- `scripts/run/run_docos_rollout.py`
- `scripts/run/run_docs.py`
- `scripts/run/run_docstr_coverage.py`
- `scripts/run/run_examples.py`
- `scripts/run/run_gitlab_ci_local.py`
- `scripts/run/run_gitleaks_local.py`
- `scripts/run/run_grimp.py`
- `scripts/run/run_ide_apply.py`
- `scripts/run/run_import_linter.py`
- `scripts/run/run_integration_stack.py`
- `scripts/run/run_integration_suite.py`
- `scripts/run/run_markdown_format.py`
- `scripts/run/run_matrix_tests.py`
- `scripts/run/run_mcp_inspector.py`
- `scripts/run/run_mermaid_layout_compare.py`
- `scripts/run/run_mermaid_render.py`
- `scripts/run/run_mutation_tests.py`
- `scripts/run/run_mypy.py`
- `scripts/run/run_pip_audit.py`
- `scripts/run/run_policy.py`
- `scripts/run/run_public_api_inventory.py`
- `scripts/run/run_pyan.py`
- `scripts/run/run_pydeps.py`
- `scripts/run/run_pydoclint.py`
- `scripts/run/run_pyreverse.py`
- `scripts/run/run_tests.py`
- `scripts/run/run_tox_docker_matrix.py`
- `scripts/run/run_ty.py`
- `scripts/run/run_vale.py`
- `scripts/run/run_wsgi_service.py`
- `scripts/smoke/smoke_artifact_hygiene.py`
- `scripts/smoke/smoke_connectors.py`
- `scripts/smoke/smoke_dataframe_io.py`
- `scripts/sync/sync_ci_templates.py`
- `scripts/sync/sync_cli_inventory.py`
- `scripts/sync/sync_format_selection_guide.py`
- `scripts/sync/sync_ide_settings.py`
- `scripts/sync/sync_mcp_examples.py`
- `scripts/sync/sync_package_build_targets.py`
- `scripts/sync/sync_package_metadata.py`
- `scripts/sync/sync_package_metadata_policy.py`
- `scripts/sync/sync_tooling_lists.py`
- `scripts/sync/update_design_doc_counts.py`

### Appendix G: Package Inventory (`packages`, 31)

- `packages/di-effect-ai`
- `packages/di-effect-api`
- `packages/di-effect-async`
- `packages/di-effect-cli`
- `packages/di-effect-cloud`
- `packages/di-effect-collections`
- `packages/di-effect-compat`
- `packages/di-effect-core`
- `packages/di-effect-data`
- `packages/di-effect-dataeng`
- `packages/di-effect-dataframe`
- `packages/di-effect-db`
- `packages/di-effect-distributed`
- `packages/di-effect-events`
- `packages/di-effect-fp`
- `packages/di-effect-governance`
- `packages/di-effect-observability`
- `packages/di-effect-orchestration`
- `packages/di-effect-perf`
- `packages/di-effect-reactive`
- `packages/di-effect-saga`
- `packages/di-effect-security`
- `packages/di-effect-serialization`
- `packages/di-effect-stdlib`
- `packages/di-effect-stream`
- `packages/di-effect-system`
- `packages/di-effect-test`
- `packages/di-effect-text`
- `packages/di-effect-tooling`
- `packages/di-effect-validators`
- `packages/di-effect-web`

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

### Appendix J: Governance Runbooks (`docs/ssot/guides/reference/runbooks`, 10)

- `docs/ssot/guides/reference/runbooks/01_ENVIRONMENT_SETUP.md`
- `docs/ssot/guides/reference/runbooks/02_POLICY_GATES.md`
- `docs/ssot/guides/reference/runbooks/03_TESTS_AND_DOCS.md`
- `docs/ssot/guides/reference/runbooks/04_ANALYSIS_AND_ARCH.md`
- `docs/ssot/guides/reference/runbooks/05_SCENARIOS_AND_IR.md`
- `docs/ssot/guides/reference/runbooks/06_OPS_AND_DIAGNOSTICS.md`
- `docs/ssot/guides/reference/runbooks/07_BENCHMARKS.md`
- `docs/ssot/guides/reference/runbooks/08_MAINTENANCE_AND_SYNC.md`
- `docs/ssot/guides/reference/runbooks/09_JUSTFILE_AND_CI.md`
- `docs/ssot/guides/reference/runbooks/README.md`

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
