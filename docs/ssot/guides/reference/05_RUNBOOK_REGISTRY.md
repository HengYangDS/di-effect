# Runbook Registry

- **Status**: Active
- **Last Updated**: 2026-03-05
- **Reference map**: [Reference Guides Index](README.md)

**Reference guide** | canonical run/test commands (SSOT)

Back: [Guides - Reference](README.md)

---

## Scope

- Single source for command invocations referenced by docs and scripts.
- Commands assume repo root unless stated otherwise.
- Use this registry for the exact CLI forms; other docs focus on intent.
- Install `pre-commit` locally to enforce SSOT gates from `.pre-commit-config.yaml`.
- Evidence directories may include `assumptions.json` when defaults are applied.

---

## Evidence Assumptions

When a script applies safe defaults without confirmation, it records the choice in
`assumptions.json` under the evidence directory. Treat entries with `revisit=true` as items that
need follow-up configuration or explicit flags. See `09_AUTONOMOUS_EXECUTION.md` for the protocol
and assumption schema.

---

## CLI Inventory (Auto)

<!-- CLI-INVENTORY:START -->

| Command                                                              | Purpose                                                                                     | Source                                                                    |
| -------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| `python -m di_effect_cli.agents.cli`                                 | Agent coordination CLI (control-plane).                                                     | `packages/di-effect-cli/src/di_effect_cli/agents/cli.py`                  |
| `python -m di_effect_tooling.mcp`                                    | Unified MCP CLI (install, smoke, render, paths).                                            | `packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py`             |
| `python -m di_effect_tooling.mcp.servers.agents`                     | MCP server for control-plane agent automation commands.                                     | `packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/agents.py`  |
| `python -m di_effect_tooling.mcp.servers.runbook`                    | MCP server for runbook registry lookups.                                                    | `packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/runbook.py` |
| `python -m di_effect_tooling.mcp.servers.ssot`                       | MCP server for SSOT and rules lookups.                                                      | `packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/ssot.py`    |
| `python -m di_effect_tooling.tools.likec4`                           | Run LikeC4 CLI with repo-standard tooling layout.                                           | `packages/di-effect-tooling/src/di_effect_tooling/tools/likec4.py`        |
| `python -m scripts.benchmarks.baseline`                              | Manage benchmark baseline snapshots.                                                        | `scripts/benchmarks/baseline.py`                                          |
| `python -m scripts.benchmarks.compare`                               | Compare benchmark results against baseline.                                                 | `scripts/benchmarks/compare.py`                                           |
| `python -m scripts.checks.check_adr_metadata`                        | Validate ADR metadata against the Version History table.                                    | `scripts/checks/check_adr_metadata.py`                                    |
| `python -m scripts.checks.check_cli_completions`                     | Check that CLI completion scripts are up to date.                                           | `scripts/checks/check_cli_completions.py`                                 |
| `python -m scripts.checks.check_cli_config`                          | Check CLI scripts for config option wiring.                                                 | `scripts/checks/check_cli_config.py`                                      |
| `python -m scripts.checks.check_cli_framework`                       | Ensure CLI modules use framework CLI adapters instead of direct parser imports.             | `scripts/checks/check_cli_framework.py`                                   |
| `python -m scripts.checks.check_cli_smoke`                           | Smoke test CLI scripts by running --help (and --version when available).                    | `scripts/checks/check_cli_smoke.py`                                       |
| `python -m scripts.checks.check_commit_messages`                     | Validate commit subjects against Conventional Commit rules.                                 | `scripts/checks/check_commit_messages.py`                                 |
| `python -m scripts.checks.check_diff_coverage`                       | Check coverage on changed lines using a coverage JSON report.                               | `scripts/checks/check_diff_coverage.py`                                   |
| `python -m scripts.checks.check_doc_anchors`                         | Check internal markdown anchor links in docs/ssot.                                          | `scripts/checks/check_doc_anchors.py`                                     |
| `python -m scripts.checks.check_doc_contracts`                       | Validate markdown documents against DocOS contract rules.                                   | `scripts/checks/check_doc_contracts.py`                                   |
| `python -m scripts.checks.check_doc_format`                          | Check documentation formatting issues.                                                      | `scripts/checks/check_doc_format.py`                                      |
| `python -m scripts.checks.check_doc_freshness`                       | Check documentation freshness based on governance policy.                                   | `scripts/checks/check_doc_freshness.py`                                   |
| `python -m scripts.checks.check_doc_modules`                         | Validate doc commands that invoke local modules.                                            | `scripts/checks/check_doc_modules.py`                                     |
| `python -m scripts.checks.check_doc_naming`                          | Validate SSOT doc naming conventions.                                                       | `scripts/checks/check_doc_naming.py`                                      |
| `python -m scripts.checks.check_doc_native_markdown`                 | Fail if Sphinx/MyST-only syntax appears in Markdown.                                        | `scripts/checks/check_doc_native_markdown.py`                             |
| `python -m scripts.checks.check_doc_registry`                        | Validate REGISTRY coverage and consistency.                                                 | `scripts/checks/check_doc_registry.py`                                    |
| `python -m scripts.checks.check_doc_uniqueness`                      | Detect duplicate or near-duplicate markdown documents.                                      | `scripts/checks/check_doc_uniqueness.py`                                  |
| `python -m scripts.checks.check_format_template_schema`              | Validate format template TOML files against the template schema.                            | `scripts/checks/check_format_template_schema.py`                          |
| `python -m scripts.checks.check_guidelines_links`                    | Flag unlinked rules/guidelines\*.md references outside docs/.                               | `scripts/checks/check_guidelines_links.py`                                |
| `python -m scripts.checks.check_markdown_format`                     | Validate common Markdown formatting pitfalls.                                               | `scripts/checks/check_markdown_format.py`                                 |
| `python -m scripts.checks.check_markdown_format_idempotence`         | Ensure markdown formatting is idempotent under the canonical formatter.                     | `scripts/checks/check_markdown_format_idempotence.py`                     |
| `python -m scripts.checks.check_markdown_line_breaks`                | Fail if disallowed Markdown line-breaks or metadata formatting are used.                    | `scripts/checks/check_markdown_line_breaks.py`                            |
| `python -m scripts.checks.check_markdown_lint`                       | Run markdownlint-cli2 against Markdown files.                                               | `scripts/checks/check_markdown_lint.py`                                   |
| `python -m scripts.checks.check_markdown_math_formulas`              | Validate Markdown math formulas for common escaping/rendering issues.                       | `scripts/checks/check_markdown_math_formulas.py`                          |
| `python -m scripts.checks.check_markdown_structure`                  | Validate Markdown structure rules (thematic breaks, tables).                                | `scripts/checks/check_markdown_structure.py`                              |
| `python -m scripts.checks.check_mermaid_label_len`                   | Scan Markdown files for Mermaid labels longer than a threshold.                             | `scripts/checks/check_mermaid_label_len.py`                               |
| `python -m scripts.checks.check_mermaid_render`                      | Validate Mermaid blocks by rendering with mermaid-cli.                                      | `scripts/checks/check_mermaid_render.py`                                  |
| `python -m scripts.checks.check_module_layout`                       | Fail if module layout rules are violated in key paths.                                      | `scripts/checks/check_module_layout.py`                                   |
| `python -m scripts.checks.check_no_cjk`                              | Check SSOT docs for CJK characters.                                                         | `scripts/checks/check_no_cjk.py`                                          |
| `python -m scripts.checks.check_no_shims_or_deprecated`              | Fail when shim/re-export/deprecated-alias markers are introduced.                           | `scripts/checks/check_no_shims_or_deprecated.py`                          |
| `python -m scripts.checks.check_optional_dependencies`               | Validate optional() usage against package optional-dependencies.                            | `scripts/checks/check_optional_dependencies.py`                           |
| `python -m scripts.checks.check_optional_extras`                     | Validate optional dependency groups for SSOT/MECE.                                          | `scripts/checks/check_optional_extras.py`                                 |
| `python -m scripts.checks.check_py36_compat`                         | Check Python 3.6 compatibility for repository Python files.                                 | `scripts/checks/check_py36_compat.py`                                     |
| `python -m scripts.checks.check_pyproject_layout`                    | Check pyproject.toml layout against the SSOT formatter.                                     | `scripts/checks/check_pyproject_layout.py`                                |
| `python -m scripts.checks.check_quality_tooling_inventory`           | Validate quality tooling inventory coverage and thresholds.                                 | `scripts/checks/check_quality_tooling_inventory.py`                       |
| `python -m scripts.checks.check_ssot_metadata`                       | Validate SSOT metadata blocks include required fields.                                      | `scripts/checks/check_ssot_metadata.py`                                   |
| `python -m scripts.checks.check_superseded_adr_refs`                 | Fail if superseded ADRs are referenced without annotation.                                  | `scripts/checks/check_superseded_adr_refs.py`                             |
| `python -m scripts.checks.check_ty_baseline`                         | Check ty baseline integrity and non-regression policy.                                      | `scripts/checks/check_ty_baseline.py`                                     |
| `python -m scripts.checks.check_typevar_imports`                     | Lint script to ensure canonical TypeVars are imported from types.py.                        | `scripts/checks/check_typevar_imports.py`                                 |
| `python -m scripts.checks.check_version_history`                     | Check SSOT docs for version history sections.                                               | `scripts/checks/check_version_history.py`                                 |
| `python -m scripts.checks.check_visibility_paths`                    | Fail when package imports reach into other packages' private modules.                       | `scripts/checks/check_visibility_paths.py`                                |
| `python -m scripts.checks.check_work_tracking_control_plane_lock`    | Validate single-master work-tracking control-plane lock semantics.                          | `scripts/checks/check_work_tracking_control_plane_lock.py`                |
| `python -m scripts.checks.validate_policy_registry`                  | Validate the policy registry TOML.                                                          | `scripts/checks/validate_policy_registry.py`                              |
| `python -m scripts.docs.generate_ssot_views`                         | Sync SSOT control-plane registry from markdown/filesystem sources.                          | `scripts/docs/generate_ssot_views.py`                                     |
| `python -m scripts.docs.new_doc`                                     | Create and register a new SSOT document via control-plane scaffolding.                      | `scripts/docs/new_doc.py`                                                 |
| `python -m scripts.env.bootstrap_env`                                | Print environment bootstrap commands for common tooling.                                    | `scripts/env/bootstrap_env.py`                                            |
| `python -m scripts.generate.generate_completions`                    | Generate shell completion scripts for repo CLI apps.                                        | `scripts/generate/generate_completions.py`                                |
| `python -m scripts.generate.generate_dev_requirements`               | Generate .config/requirements/requirements-dev.txt from package dependencies and dev tools. | `scripts/generate/generate_dev_requirements.py`                           |
| `python -m scripts.generate.generate_governance_mapping`             | Generate policy-to-code governance mapping artifacts.                                       | `scripts/generate/generate_governance_mapping.py`                         |
| `python -m scripts.generate.generate_optional_requirement_groups`    | Generate grouped optional requirement files (pydantic split + profiles).                    | `scripts/generate/generate_optional_requirement_groups.py`                |
| `python -m scripts.generate.generate_package_requirements`           | Generate package requirements.txt files from package pyproject.toml.                        | `scripts/generate/generate_package_requirements.py`                       |
| `python -m scripts.generate.generate_policy_appendix`                | Generate the policy appendix table from the registry.                                       | `scripts/generate/generate_policy_appendix.py`                            |
| `python -m scripts.generate.generate_pyproject_layout`               | Generate canonical pyproject.toml layout for packages.                                      | `scripts/generate/generate_pyproject_layout.py`                           |
| `python -m scripts.generate.generate_quality_tool_inventory`         | Generate quality tooling inventory artifacts.                                               | `scripts/generate/generate_quality_tool_inventory.py`                     |
| `python -m scripts.generate.generate_resource_registry`              | Generate resource registry and lock data from resource packs.                               | `scripts/generate/generate_resource_registry.py`                          |
| `python -m scripts.generate.resource_tool`                           | Resource pack helper tooling.                                                               | `scripts/generate/resource_tool.py`                                       |
| `python -m scripts.git.fast_forward_master`                          | Fast-forward master from dev with guardrails.                                               | `scripts/git/fast_forward_master.py`                                      |
| `python -m scripts.git.setup`                                        | Git setup command.                                                                          | `scripts/git/setup.py`                                                    |
| `python -m scripts.lint.check_doc_links`                             | Check documentation internal links for broken references.                                   | `scripts/lint/check_doc_links.py`                                         |
| `python -m scripts.maintenance.add_doc_dates`                        | Add 'Last Updated' field to documents missing it.                                           | `scripts/maintenance/add_doc_dates.py`                                    |
| `python -m scripts.maintenance.assess_temporal_migration`            | Assess Temporal runtime readiness posture for Docker-first autonomy.                        | `scripts/maintenance/assess_temporal_migration.py`                        |
| `python -m scripts.maintenance.audit_process_lifecycle`              | Audit background-process lifecycle governance across the repository.                        | `scripts/maintenance/audit_process_lifecycle.py`                          |
| `python -m scripts.maintenance.auto_optimize_docs`                   | Automatically discover and apply Markdown/Mermaid optimization opportunities.               | `scripts/maintenance/auto_optimize_docs.py`                               |
| `python -m scripts.maintenance.autonomous_evolve`                    | Run an unattended auto-repair and evolution cycle.                                          | `scripts/maintenance/autonomous_evolve.py`                                |
| `python -m scripts.maintenance.build_repo_graph_index`               | Build a lightweight repository graph index for autonomy opportunity analysis.               | `scripts/maintenance/build_repo_graph_index.py`                           |
| `python -m scripts.maintenance.capture_runtime_process_inventory`    | Capture Docker runtime process inventory for autonomy governance.                           | `scripts/maintenance/capture_runtime_process_inventory.py`                |
| `python -m scripts.maintenance.classify_doc_changes`                 | Classify Markdown changes as format-only or content updates.                                | `scripts/maintenance/classify_doc_changes.py`                             |
| `python -m scripts.maintenance.clean_artifacts`                      | Clean non-canonical artifacts from the repository root.                                     | `scripts/maintenance/clean_artifacts.py`                                  |
| `python -m scripts.maintenance.cleanup_host_runtime_residue`         | Check and clean host runtime residues under Docker-first Temporal governance.               | `scripts/maintenance/cleanup_host_runtime_residue.py`                     |
| `python -m scripts.maintenance.diff_compliance_report`               | Diff compliance reports to highlight new format violations.                                 | `scripts/maintenance/diff_compliance_report.py`                           |
| `python -m scripts.maintenance.discover_refactor_opportunities`      | Discover and rank refactor opportunities from repo telemetry and code structure.            | `scripts/maintenance/discover_refactor_opportunities.py`                  |
| `python -m scripts.maintenance.discover_skill_opportunities`         | Discover and rank skill evolution opportunities from repo telemetry.                        | `scripts/maintenance/discover_skill_opportunities.py`                     |
| `python -m scripts.maintenance.format_migration_audit`               | Generate a migration backlog for format selection violations.                               | `scripts/maintenance/format_migration_audit.py`                           |
| `python -m scripts.maintenance.generate_abstraction_recommendations` | Generate abstraction/unification recommendations from opportunities and graph index.        | `scripts/maintenance/generate_abstraction_recommendations.py`             |
| `python -m scripts.maintenance.generate_agentic_visual_dashboard`    | Generate a read-only visual dashboard for OpenSpec, runtime tasks, and feature workspaces.  | `scripts/maintenance/generate_agentic_visual_dashboard.py`                |
| `python -m scripts.maintenance.generate_docs_toctree`                | Generate a complete docs toctree for linkcheck inputs.                                      | `scripts/maintenance/generate_docs_toctree.py`                            |
| `python -m scripts.maintenance.generate_governance_scorecard`        | Generate governance scorecard artifacts.                                                    | `scripts/maintenance/generate_governance_scorecard.py`                    |
| `python -m scripts.maintenance.generate_governance_weekly_report`    | Generate weekly section-governance trend reports.                                           | `scripts/maintenance/generate_governance_weekly_report.py`                |
| `python -m scripts.maintenance.generate_guidelines_bundle`           | Generate a bundled guidelines markdown file from rules/guidelines.                          | `scripts/maintenance/generate_guidelines_bundle.py`                       |
| `python -m scripts.maintenance.generate_temporal_capacity_report`    | Generate Temporal capacity/performance report from runtime artifacts.                       | `scripts/maintenance/generate_temporal_capacity_report.py`                |
| `python -m scripts.maintenance.generate_ty_baseline_report`          | Generate ty baseline analytics report.                                                      | `scripts/maintenance/generate_ty_baseline_report.py`                      |
| `python -m scripts.maintenance.harden_collaboration`                 | Discover and apply collaboration hardening opportunities.                                   | `scripts/maintenance/harden_collaboration.py`                             |
| `python -m scripts.maintenance.ingest_external_knowledge`            | Ingest allowlisted web knowledge sources into local autonomy memory artifacts.              | `scripts/maintenance/ingest_external_knowledge.py`                        |
| `python -m scripts.maintenance.maintain_autonomy_memory`             | Maintain autonomy memory databases (retention, pruning, compaction).                        | `scripts/maintenance/maintain_autonomy_memory.py`                         |
| `python -m scripts.maintenance.manage_autonomy_runtime`              | Unified autonomy runtime manager with Docker-only execution semantics.                      | `scripts/maintenance/manage_autonomy_runtime.py`                          |
| `python -m scripts.maintenance.manage_autonomy_service`              | Unified autonomy service control-plane for Temporal-first lifecycle actions.                | `scripts/maintenance/manage_autonomy_service.py`                          |
| `python -m scripts.maintenance.manage_temporal_runtime`              | Manage Temporal runtime for autonomous scheduler execution.                                 | `scripts/maintenance/manage_temporal_runtime.py`                          |
| `python -m scripts.maintenance.manage_temporal_schedules`            | Manage Temporal schedules for Docker-first autonomous runtime.                              | `scripts/maintenance/manage_temporal_schedules.py`                        |
| `python -m scripts.maintenance.normalize_line_endings`               | Normalize line endings (LF) and optionally strip UTF-8 BOM markers.                         | `scripts/maintenance/normalize_line_endings.py`                           |
| `python -m scripts.maintenance.normalize_markdown_compact_metrics`   | Normalize compact markdown metric lines into bullet lists.                                  | `scripts/maintenance/normalize_markdown_compact_metrics.py`               |
| `python -m scripts.maintenance.normalize_markdown_eof`               | Normalize trailing blank lines in Markdown files.                                           | `scripts/maintenance/normalize_markdown_eof.py`                           |
| `python -m scripts.maintenance.normalize_markdown_reference_breaks`  | Normalize reference line breaks in Markdown headers/footers and reference lists.            | `scripts/maintenance/normalize_markdown_reference_breaks.py`              |
| `python -m scripts.maintenance.normalize_markdown_thematic_breaks`   | Normalize thematic breaks in Markdown files.                                                | `scripts/maintenance/normalize_markdown_thematic_breaks.py`               |
| `python -m scripts.maintenance.normalize_mermaid_inline_renderer`    | Normalize redundant Mermaid inline renderer overrides in Markdown files.                    | `scripts/maintenance/normalize_mermaid_inline_renderer.py`                |
| `python -m scripts.maintenance.normalize_mermaid_long_labels`        | Normalize Mermaid long labels by inserting deterministic line breaks.                       | `scripts/maintenance/normalize_mermaid_long_labels.py`                    |
| `python -m scripts.maintenance.normalize_mermaid_spacing`            | Normalize Mermaid flowchart spacing overrides in Markdown files.                            | `scripts/maintenance/normalize_mermaid_spacing.py`                        |
| `python -m scripts.maintenance.normalize_module_layout`              | Normalize module layout section ordering and divider spacing.                               | `scripts/maintenance/normalize_module_layout.py`                          |
| `python -m scripts.maintenance.normalize_tools_state`                | Normalize tool state from tools/ into var/tools.                                            | `scripts/maintenance/normalize_tools_state.py`                            |
| `python -m scripts.maintenance.normalize_var_layout`                 | Normalize var/ layout into canonical subdirectories.                                        | `scripts/maintenance/normalize_var_layout.py`                             |
| `python -m scripts.maintenance.plan_ty_debt_waves`                   | Generate ty baseline remediation wave plans.                                                | `scripts/maintenance/plan_ty_debt_waves.py`                               |
| `python -m scripts.maintenance.prune_autonomy_dangling_images`       | List/prune dangling Docker images for the autonomy compose project.                         | `scripts/maintenance/prune_autonomy_dangling_images.py`                   |
| `python -m scripts.maintenance.rebalance_docs`                       | Generate DocOS rebalance suggestions for document structure health.                         | `scripts/maintenance/rebalance_docs.py`                                   |
| `python -m scripts.maintenance.record_quality_trends`                | Record quality trend metrics for lint/doc/layout checks.                                    | `scripts/maintenance/record_quality_trends.py`                            |
| `python -m scripts.maintenance.run_autonomous_if_dirty`              | Poll git status and run autonomous evolve commit flow only when changes exist.              | `scripts/maintenance/run_autonomous_if_dirty.py`                          |
| `python -m scripts.maintenance.run_autonomy_foundation_rollout`      | Execute autonomy foundation stage lanes and emit a consolidated report.                     | `scripts/maintenance/run_autonomy_foundation_rollout.py`                  |
| `python -m scripts.maintenance.run_autonomy_full_rollout`            | Execute autonomy full stage lanes and emit a consolidated report.                           | `scripts/maintenance/run_autonomy_full_rollout.py`                        |
| `python -m scripts.maintenance.run_cutover_stage_rollout`            | Execute semantic cutover stage lanes and emit a consolidated report.                        | `scripts/maintenance/run_cutover_stage_rollout.py`                        |
| `python -m scripts.maintenance.run_destructive_refactor_lane`        | Run a controlled destructive-refactor lane with charter and hard gates.                     | `scripts/maintenance/run_destructive_refactor_lane.py`                    |
| `python -m scripts.maintenance.run_diff_validation`                  | Run differential validation gates for changed files.                                        | `scripts/maintenance/run_diff_validation.py`                              |
| `python -m scripts.maintenance.run_single_agent_orchestrator`        | Run a single-agent, role-based autonomy cycle with structured artifacts.                    | `scripts/maintenance/run_single_agent_orchestrator.py`                    |
| `python -m scripts.maintenance.run_temporal_governance_cycle`        | Run unattended temporal governance cycle and emit consolidated report.                      | `scripts/maintenance/run_temporal_governance_cycle.py`                    |
| `python -m scripts.maintenance.run_temporal_worker`                  | Run Temporal command worker for autonomous scheduler dispatch.                              | `scripts/maintenance/run_temporal_worker.py`                              |
| `python -m scripts.maintenance.scaffold_creative_mode`               | Scaffold creative-destructive evidence templates.                                           | `scripts/maintenance/scaffold_creative_mode.py`                           |
| `python -m scripts.maintenance.scaffold_format_templates`            | Scaffold format templates for repo configs.                                                 | `scripts/maintenance/scaffold_format_templates.py`                        |
| `python -m scripts.maintenance.scaffold_section_headers`             | Scaffold section-header blocks for changed or selected non-Markdown files.                  | `scripts/maintenance/scaffold_section_headers.py`                         |
| `python -m scripts.maintenance.scan_placeholders`                    | Scan documentation for placeholder tokens outside template roots.                           | `scripts/maintenance/scan_placeholders.py`                                |
| `python -m scripts.maintenance.style_opportunity_autopilot`          | Discover and optionally apply style/readability opportunities.                              | `scripts/maintenance/style_opportunity_autopilot.py`                      |
| `python -m scripts.maintenance.summarize_assumptions`                | Summarize assumption logs from evidence directories.                                        | `scripts/maintenance/summarize_assumptions.py`                            |
| `python -m scripts.maintenance.sync_refactor_opportunity_tasks`      | Sync ranked refactor opportunities into control-plane work-item backlog.                    | `scripts/maintenance/sync_refactor_opportunity_tasks.py`                  |
| `python -m scripts.maintenance.sync_skill_evolution_tasks`           | Sync ranked skill opportunities into control-plane work-item backlog.                       | `scripts/maintenance/sync_skill_evolution_tasks.py`                       |
| `python -m scripts.maintenance.sync_specfact_drift_gitlab`           | Sync SpecFact drift findings into GitLab issues with owner and SLA labels.                  | `scripts/maintenance/sync_specfact_drift_gitlab.py`                       |
| `python -m scripts.maintenance.sync_tools_env_local`                 | Sync tools environment local layout from the template while preserving local overrides.     | `scripts/maintenance/sync_tools_env_local.py`                             |
| `python -m scripts.maintenance.tune_skill_opportunity_weights`       | Learn skill opportunity scoring weights from control-plane task outcomes.                   | `scripts/maintenance/tune_skill_opportunity_weights.py`                   |
| `python -m scripts.maintenance.tune_skill_sync_policy`               | Tune skill opportunity sync thresholds from historical outcomes.                            | `scripts/maintenance/tune_skill_sync_policy.py`                           |
| `python -m scripts.maintenance.update_doc_auto_blocks`               | Update auto-generated documentation blocks.                                                 | `scripts/maintenance/update_doc_auto_blocks.py`                           |
| `python -m scripts.ops.airflow_ops`                                  | Airflow docker-compose helper for pause/trigger/clean operations.                           | `scripts/ops/airflow_ops.py`                                              |
| `python -m scripts.ops.bootstrap_agentic_team_workspace`             | Bootstrap local agentic team workspace (provider-aware MCP + role templates).               | `scripts/ops/bootstrap_agentic_team_workspace.py`                         |
| `python -m scripts.ops.capture_rollout_checkpoint`                   | Capture rollout checkpoint and handoff artifacts for cross-dialog recovery.                 | `scripts/ops/capture_rollout_checkpoint.py`                               |
| `python -m scripts.run.run_act`                                      | Run GitHub Actions workflows locally with act.                                              | `scripts/run/run_act.py`                                                  |
| `python -m scripts.run.run_agentic_mermaid_ci_gate`                  | Run a fast Agentic Mermaid gate focused on changed markdown files.                          | `scripts/run/run_agentic_mermaid_ci_gate.py`                              |
| `python -m scripts.run.run_agentic_mermaid_pipeline`                 | Run an agentic Mermaid optimization pipeline end-to-end.                                    | `scripts/run/run_agentic_mermaid_pipeline.py`                             |
| `python -m scripts.run.run_agentic_workflow`                         | Run an agentic workflow with guardrailed automation defaults.                               | `scripts/run/run_agentic_workflow.py`                                     |
| `python -m scripts.run.run_architecture_graphs`                      | Generate architecture graphs and summary reports.                                           | `scripts/run/run_architecture_graphs.py`                                  |
| `python -m scripts.run.run_bandit`                                   | Run Bandit security checks with repo defaults.                                              | `scripts/run/run_bandit.py`                                               |
| `python -m scripts.run.run_benchmarks`                               | Run pytest benchmarks with repo defaults.                                                   | `scripts/run/run_benchmarks.py`                                           |
| `python -m scripts.run.run_changed_tests`                            | Run tests based on git changes.                                                             | `scripts/run/run_changed_tests.py`                                        |
| `python -m scripts.run.run_ci_emulators`                             | Run CI emulators (act and gitlab-ci-local) with readiness checks.                           | `scripts/run/run_ci_emulators.py`                                         |
| `python -m scripts.run.run_ci_pipeline`                              | Run CI gates with Docker-gate enforcement for local execution.                              | `scripts/run/run_ci_pipeline.py`                                          |
| `python -m scripts.run.run_compliance_report`                        | Generate a compliance report for format selection and resource policies.                    | `scripts/run/run_compliance_report.py`                                    |
| `python -m scripts.run.run_daily_snapshots`                          | Run daily evidence snapshots for policy and data platform golden path.                      | `scripts/run/run_daily_snapshots.py`                                      |
| `python -m scripts.run.run_data_platform_examples`                   | Run data platform example scripts with the repo PYTHONPATH.                                 | `scripts/run/run_data_platform_examples.py`                               |
| `python -m scripts.run.run_data_platform_golden_path`                | Run the data platform golden path scenario.                                                 | `scripts/run/run_data_platform_golden_path.py`                            |
| `python -m scripts.run.run_diagram_design_workflow`                  | Run an autonomous diagram-design workflow with LikeC4 and Mermaid checks.                   | `scripts/run/run_diagram_design_workflow.py`                              |
| `python -m scripts.run.run_doc_checks`                               | Run documentation checks (repo-wide Markdown + SSOT + Sphinx linkcheck).                    | `scripts/run/run_doc_checks.py`                                           |
| `python -m scripts.run.run_doc_checks_fast`                          | Run fast doc checks on changed Markdown files.                                              | `scripts/run/run_doc_checks_fast.py`                                      |
| `python -m scripts.run.run_docos_rollout`                            | Run DocOS v2 rollout batches in a non-interactive pipeline.                                 | `scripts/run/run_docos_rollout.py`                                        |
| `python -m scripts.run.run_docs`                                     | Build documentation with Sphinx.                                                            | `scripts/run/run_docs.py`                                                 |
| `python -m scripts.run.run_docstr_coverage`                          | Run docstr-coverage with repo defaults.                                                     | `scripts/run/run_docstr_coverage.py`                                      |
| `python -m scripts.run.run_examples`                                 | Run example scripts with the repo PYTHONPATH.                                               | `scripts/run/run_examples.py`                                             |
| `python -m scripts.run.run_gitlab_ci_local`                          | Run GitLab CI jobs locally via gitlab-ci-local.                                             | `scripts/run/run_gitlab_ci_local.py`                                      |
| `python -m scripts.run.run_gitleaks_local`                           | Run local gitleaks checks with optional JSON report generation.                             | `scripts/run/run_gitleaks_local.py`                                       |
| `python -m scripts.run.run_grimp`                                    | Build Grimp import graphs for repo modules.                                                 | `scripts/run/run_grimp.py`                                                |
| `python -m scripts.run.run_ide_apply`                                | Apply the tracked PyCharm template to a local IDE settings directory.                       | `scripts/run/run_ide_apply.py`                                            |
| `python -m scripts.run.run_import_linter`                            | Run Import Linter with repo-standard configuration.                                         | `scripts/run/run_import_linter.py`                                        |
| `python -m scripts.run.run_integration_stack`                        | Manage the integration docker compose stack.                                                | `scripts/run/run_integration_stack.py`                                    |
| `python -m scripts.run.run_integration_suite`                        | Run integration stack and connector tests.                                                  | `scripts/run/run_integration_suite.py`                                    |
| `python -m scripts.run.run_markdown_format`                          | Format Markdown files with mdformat.                                                        | `scripts/run/run_markdown_format.py`                                      |
| `python -m scripts.run.run_matrix_tests`                             | Run test matrix across multiple Python versions.                                            | `scripts/run/run_matrix_tests.py`                                         |
| `python -m scripts.run.run_mcp_inspector`                            | Run MCP inspector and contract checks with CI-friendly defaults.                            | `scripts/run/run_mcp_inspector.py`                                        |
| `python -m scripts.run.run_mermaid_layout_compare`                   | Render Mermaid diagrams with two layout renderers for visual comparison.                    | `scripts/run/run_mermaid_layout_compare.py`                               |
| `python -m scripts.run.run_mermaid_render`                           | Run Mermaid render checks with optional overrides.                                          | `scripts/run/run_mermaid_render.py`                                       |
| `python -m scripts.run.run_mutation_tests`                           | Run mutation tests using mutmut (optional).                                                 | `scripts/run/run_mutation_tests.py`                                       |
| `python -m scripts.run.run_mypy`                                     | Run mypy with SSOT Python target.                                                           | `scripts/run/run_mypy.py`                                                 |
| `python -m scripts.run.run_pip_audit`                                | Run pip-audit with repo defaults.                                                           | `scripts/run/run_pip_audit.py`                                            |
| `python -m scripts.run.run_planning_archive_candidate_queue_dry_run` | Run planning/02 archive-candidate queue dry-run checks.                                     | `scripts/run/run_planning_archive_candidate_queue_dry_run.py`             |
| `python -m scripts.run.run_policy`                                   | Run policy gates for SSOT alignment and dependency hygiene.                                 | `scripts/run/run_policy.py`                                               |
| `python -m scripts.run.run_problem_triggered_acceptance`             | Run one unified problem-triggered acceptance bundle.                                        | `scripts/run/run_problem_triggered_acceptance.py`                         |
| `python -m scripts.run.run_public_api_inventory`                     | Collect public API inventory from `__all__` exports.                                        | `scripts/run/run_public_api_inventory.py`                                 |
| `python -m scripts.run.run_pyan`                                     | Run pyan call graph generation with repo defaults.                                          | `scripts/run/run_pyan.py`                                                 |
| `python -m scripts.run.run_pydeps`                                   | Run pydeps for module dependency graphs.                                                    | `scripts/run/run_pydeps.py`                                               |
| `python -m scripts.run.run_pyreverse`                                | Run Pyreverse for architecture diagrams.                                                    | `scripts/run/run_pyreverse.py`                                            |
| `python -m scripts.run.run_quality_advisory_audits`                  | Run advisory quality audits for gaps outside primary policy chain.                          | `scripts/run/run_quality_advisory_audits.py`                              |
| `python -m scripts.run.run_quality_strict_audits`                    | Run strict quality profile audits across lint/format/prose tools.                           | `scripts/run/run_quality_strict_audits.py`                                |
| `python -m scripts.run.run_spec_toolchain_probe`                     | Run OpenSpec/SpecKit/SpecFact CLI acceptance probe with triage output.                      | `scripts/run/run_spec_toolchain_probe.py`                                 |
| `python -m scripts.run.run_tests`                                    | Cross-platform test runner for di-effect.                                                   | `scripts/run/run_tests.py`                                                |
| `python -m scripts.run.run_tox_docker_matrix`                        | Run tox compatibility envs in Docker across supported Python versions.                      | `scripts/run/run_tox_docker_matrix.py`                                    |
| `python -m scripts.run.run_ty`                                       | Run ty type checking with repository defaults.                                              | `scripts/run/run_ty.py`                                                   |
| `python -m scripts.run.run_vale`                                     | Run Vale prose lint with baseline support.                                                  | `scripts/run/run_vale.py`                                                 |
| `python -m scripts.run.run_work_tracking_cutover_dry_run`            | Run a bundled work-tracking cutover dry-run across key validation steps.                    | `scripts/run/run_work_tracking_cutover_dry_run.py`                        |
| `python -m scripts.run.run_work_tracking_daily_reconcile`            | Run and archive daily work-tracking dual-track reconcile snapshots.                         | `scripts/run/run_work_tracking_daily_reconcile.py`                        |
| `python -m scripts.run.run_work_tracking_dual_track_reconcile`       | Reconcile work-item state across two providers in dual-track windows.                       | `scripts/run/run_work_tracking_dual_track_reconcile.py`                   |
| `python -m scripts.run.run_work_tracking_master_switch_drill`        | Run forward + rollback work-tracking master-switch drill in one bundle.                     | `scripts/run/run_work_tracking_master_switch_drill.py`                    |
| `python -m scripts.run.run_work_tracking_master_switch_snapshot`     | Run and archive recurring work-tracking master-switch drill snapshots.                      | `scripts/run/run_work_tracking_master_switch_snapshot.py`                 |
| `python -m scripts.run.run_work_tracking_ops_cycle`                  | Run one unified work-tracking operations cycle and archive evidence.                        | `scripts/run/run_work_tracking_ops_cycle.py`                              |
| `python -m scripts.run.run_work_tracking_provider`                   | Report work-tracking provider status from policy and environment.                           | `scripts/run/run_work_tracking_provider.py`                               |
| `python -m scripts.run.run_work_tracking_stability_window`           | Run and evaluate a work-tracking stability window for cutover hardening.                    | `scripts/run/run_work_tracking_stability_window.py`                       |
| `python -m scripts.run.run_work_tracking_state_mirror`               | Mirror task state from a source provider to a target provider.                              | `scripts/run/run_work_tracking_state_mirror.py`                           |
| `python -m scripts.run.run_wsgi_service`                             | Run or smoke-test the WSGI service example with repo PYTHONPATH.                            | `scripts/run/run_wsgi_service.py`                                         |
| `python -m scripts.run.run_youtrack_channel_poc`                     | Run a local-first YouTrack channel proof-of-concept report.                                 | `scripts/run/run_youtrack_channel_poc.py`                                 |
| `python -m scripts.sync.sync_ci_templates`                           | Sync hosted CI files from repo templates.                                                   | `scripts/sync/sync_ci_templates.py`                                       |
| `python -m scripts.sync.sync_cli_inventory`                          | Sync CLI inventory block in the runbook registry.                                           | `scripts/sync/sync_cli_inventory.py`                                      |
| `python -m scripts.sync.sync_format_selection_guide`                 | Sync JSON allowlist table in the format selection guide.                                    | `scripts/sync/sync_format_selection_guide.py`                             |
| `python -m scripts.sync.sync_ide_settings`                           | Sync PyCharm IDE settings from SSOT (template in config/ide/pycharm).                       | `scripts/sync/sync_ide_settings.py`                                       |
| `python -m scripts.sync.sync_internal_imports_policy`                | Sync path-level internal package allowlists in internal imports policy.                     | `scripts/sync/sync_internal_imports_policy.py`                            |
| `python -m scripts.sync.sync_mcp_examples`                           | Sync MCP example overlays from packaged MCP templates.                                      | `scripts/sync/sync_mcp_examples.py`                                       |
| `python -m scripts.sync.sync_package_build_targets`                  | Sync Hatch wheel build targets in package pyproject.toml files.                             | `scripts/sync/sync_package_build_targets.py`                              |
| `python -m scripts.sync.sync_package_metadata`                       | Sync package metadata fields from the canonical package across packages.                    | `scripts/sync/sync_package_metadata.py`                                   |
| `python -m scripts.sync.sync_package_metadata_policy`                | Sync package metadata policy extras tables from package pyprojects.                         | `scripts/sync/sync_package_metadata_policy.py`                            |
| `python -m scripts.sync.sync_tooling_lists`                          | Sync tooling package lists and Python targets in root pyproject.toml (SSOT).                | `scripts/sync/sync_tooling_lists.py`                                      |
| `python -m scripts.sync.update_design_doc_counts`                    | Update design-doc line counts in docs/ssot README and core status.                          | `scripts/sync/update_design_doc_counts.py`                                |
| `python -m tools.data_map.scripts.run_local`                         | Cross-platform runner for local data map snapshots.                                         | `tools/data_map/scripts/run_local.py`                                     |
| `python -m tools.dolphinscheduler.flows.quant_daily_export`          | Export a fine-grained DolphinScheduler payload from PipelineSpec.                           | `tools/dolphinscheduler/flows/quant_daily_export.py`                      |

<!-- CLI-INVENTORY:END -->

---

## Runbook Index

Use these focused runbooks for exact commands by workflow.

- [Runbooks - Reference](runbooks/README.md): runbook index and navigation.
- [Runbook: Environment Setup](runbooks/01_ENVIRONMENT_SETUP.md): Environment bootstrap,
  dependency installs, and key flags.
- [Runbook: Policy + SSOT Gates](runbooks/02_POLICY_GATES.md): Policy gates and direct SSOT checks.
- [Runbook: Tests + Docs + Quality](runbooks/03_TESTS_AND_DOCS.md): Tests, documentation publishing,
  and local code-quality gates.
- [Runbook: Architecture + Analysis](runbooks/04_ANALYSIS_AND_ARCH.md): Architecture graphs,
  dependency analysis, and security scans.
- [Runbook: Scenarios + IR](runbooks/05_SCENARIOS_AND_IR.md): Examples, scenarios, and
  IR/governance flows.
- [Runbook: Ops + Diagnostics](runbooks/06_OPS_AND_DIAGNOSTICS.md): Smoke checks, tooling
  ops, and integration stack management.
- [Runbook: Benchmarks](runbooks/07_BENCHMARKS.md): Benchmark execution and baseline
  management.
- [Runbook: Maintenance + Sync](runbooks/08_MAINTENANCE_AND_SYNC.md): Maintenance routines
  and dependency/tooling sync tasks.
- [Runbook: justfile + CI](runbooks/09_JUSTFILE_AND_CI.md): justfile shortcuts, packaging,
  and CI Docker equivalents.
- [Runbook: Governance Rollout + Closure](runbooks/10_GOVERNANCE_ROLLOUT_AND_CLOSURE.md): phased
  rollout execution, evidence requirements, and hard no-residual closure gate.
