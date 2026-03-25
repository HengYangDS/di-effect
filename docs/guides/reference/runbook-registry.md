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
need follow-up configuration or explicit flags. See `autonomous-execution.md` for the protocol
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
| `python -m scripts.checks.check_doc_anchors`                         | Check internal markdown anchor links in docs.                                               | `scripts/checks/check_doc_anchors.py`                                     |
| `python -m scripts.checks.check_doc_contracts`                       | Validate markdown documents against DocOS contract rules.                                   | `scripts/checks/check_doc_contracts.py`                                   |
| `python -m scripts.checks.check_doc_depth`                           | Check that documentation directory nesting does not exceed the allowed depth.               | `scripts/checks/check_doc_depth.py`                                       |
| `python -m scripts.checks.check_doc_format`                          | Check documentation formatting issues.                                                      | `scripts/checks/check_doc_format.py`                                      |
| `python -m scripts.checks.check_doc_freshness`                       | Check documentation freshness based on governance policy.                                   | `scripts/checks/check_doc_freshness.py`                                   |
| `python -m scripts.checks.check_doc_modules`                         | Validate doc commands that invoke local modules.                                            | `scripts/checks/check_doc_modules.py`                                     |
| `python -m scripts.checks.check_doc_naming`                          | Validate doc naming conventions.                                                            | `scripts/checks/check_doc_naming.py`                                      |
| `python -m scripts.checks.check_doc_native_markdown`                 | Fail if Sphinx/MyST-only syntax appears in Markdown.                                        | `scripts/checks/check_doc_native_markdown.py`                             |
| `python -m scripts.checks.check_doc_orphan`                          | Check for orphan markdown files not registered in the DocOS registry.                       | `scripts/checks/check_doc_orphan.py`                                      |
| `python -m scripts.checks.check_doc_registry`                        | Validate REGISTRY coverage and consistency.                                                 | `scripts/checks/check_doc_registry.py`                                    |
| `python -m scripts.checks.check_doc_registry_v2`                     | Check that every registry entry has v2 schema fields.                                       | `scripts/checks/check_doc_registry_v2.py`                                 |
| `python -m scripts.checks.check_doc_sidecars`                        | Validate that registered machine documents have sidecar metadata files.                     | `scripts/checks/check_doc_sidecars.py`                                    |
| `python -m scripts.checks.check_doc_uniqueness`                      | Detect duplicate or near-duplicate markdown documents.                                      | `scripts/checks/check_doc_uniqueness.py`                                  |
| `python -m scripts.checks.check_format_template_schema`              | Validate format template TOML files against the template schema.                            | `scripts/checks/check_format_template_schema.py`                          |
| `python -m scripts.checks.check_guidelines_links`                    | Flag unlinked rules/guidelines\*.md references outside docs/.                               | `scripts/checks/check_guidelines_links.py`                                |
| `python -m scripts.checks.check_machine_doc_schema`                  | Validate machine documents against their JSON Schemas.                                      | `scripts/checks/check_machine_doc_schema.py`                              |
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
| `python -m scripts.checks.check_stable_path_integrity`               | Check that every declared stable path exists on the file system.                            | `scripts/checks/check_stable_path_integrity.py`                           |
| `python -m scripts.checks.check_superseded_adr_refs`                 | Fail if superseded ADRs are referenced without annotation.                                  | `scripts/checks/check_superseded_adr_refs.py`                             |
| `python -m scripts.checks.check_ty_baseline`                         | Check ty baseline integrity and non-regression policy.                                      | `scripts/checks/check_ty_baseline.py`                                     |
| `python -m scripts.checks.check_typevar_imports`                     | Lint script to ensure canonical TypeVars are imported from types.py.                        | `scripts/checks/check_typevar_imports.py`                                 |
| `python -m scripts.checks.check_version_history`                     | Check SSOT docs for version history sections.                                               | `scripts/checks/check_version_history.py`                                 |
| `python -m scripts.checks.check_visibility_paths`                    | Fail when package imports reach into other packages' private modules.                       | `scripts/checks/check_visibility_paths.py`                                |
| `python -m scripts.checks.check_work_tracking_control_plane_lock`    | Validate single-master work-tracking control-plane lock semantics.                          | `scripts/checks/check_work_tracking_control_plane_lock.py`                |
| `python -m scripts.checks.validate_policy_registry`                  | Validate the policy registry TOML.                                                          | `scripts/checks/validate_policy_registry.py`                              |
| `python -m scripts.docs.check_doc_impact`                            | Check that OpenSpec changes with affected_doc_ids have updated docs.                        | `scripts/docs/check_doc_impact.py`                                        |
| `python -m scripts.docs.generate_deprecated_proposals`               | Generate archive proposals for long-deprecated documents.                                   | `scripts/docs/generate_deprecated_proposals.py`                           |
| `python -m scripts.docs.generate_docos_artifacts`                    | Generate DocOS machine artifacts for the repository.                                        | `scripts/docs/generate_docos_artifacts.py`                                |
| `python -m scripts.docs.generate_health_report`                      | Generate DocOS quarterly health report.                                                     | `scripts/docs/generate_health_report.py`                                  |
| `python -m scripts.docs.generate_ssot_views`                         | Sync SSOT control-plane registry from markdown/filesystem sources.                          | `scripts/docs/generate_ssot_views.py`                                     |
| `python -m scripts.docs.generate_stale_report`                       | Generate a stale document report based on ownership review cadence.                         | `scripts/docs/generate_stale_report.py`                                   |
| `python -m scripts.docs.generate_toctree`                            | Generate catalog-driven toctree for Sphinx portal navigation.                               | `scripts/docs/generate_toctree.py`                                        |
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
| `python -m scripts.maintenance.archive_openspec_change`              | Archive one OpenSpec change via the official CLI and repo-local closeout cleanup.           | `scripts/maintenance/archive_openspec_change.py`                          |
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
| `python -m scripts.maintenance.generate_handoff_recovery_contract`   | Generate structured handoff recovery contract artifacts.                                    | `scripts/maintenance/generate_handoff_recovery_contract.py`               |
| `python -m scripts.maintenance.generate_openspec_routing_signals`    | Generate advisory OpenSpec routing-signal reports from tracked changes.                     | `scripts/maintenance/generate_openspec_routing_signals.py`                |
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
| `python -m scripts.maintenance.normalize_openspec_archive_layout`    | Normalize legacy OpenSpec archive notes into canonical archive directories.                 | `scripts/maintenance/normalize_openspec_archive_layout.py`                |
| `python -m scripts.maintenance.normalize_research_legacy_links`      | Normalize legacy documentation links to the current semantic file layout.                   | `scripts/maintenance/normalize_research_legacy_links.py`                  |
| `python -m scripts.maintenance.normalize_tools_state`                | Normalize tool state from tools/ into var/tools.                                            | `scripts/maintenance/normalize_tools_state.py`                            |
| `python -m scripts.maintenance.normalize_var_layout`                 | Normalize var/ layout into canonical subdirectories.                                        | `scripts/maintenance/normalize_var_layout.py`                             |
| `python -m scripts.maintenance.plan_ty_debt_waves`                   | Generate ty baseline remediation wave plans.                                                | `scripts/maintenance/plan_ty_debt_waves.py`                               |
| `python -m scripts.maintenance.prune_autonomy_dangling_images`       | List/prune dangling Docker images for the autonomy compose project.                         | `scripts/maintenance/prune_autonomy_dangling_images.py`                   |
| `python -m scripts.maintenance.rebalance_docs`                       | Generate DocOS rebalance suggestions for document structure health.                         | `scripts/maintenance/rebalance_docs.py`                                   |
| `python -m scripts.maintenance.record_quality_trends`                | Record quality trend metrics for lint/doc/layout checks.                                    | `scripts/maintenance/record_quality_trends.py`                            |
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
| `python -m scripts.run.run_docos_rollout`                            | Run DocOS rollout batches in a non-interactive pipeline.                                    | `scripts/run/run_docos_rollout.py`                                        |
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
| `python -m scripts.run.run_spec_toolchain_probe`                     | Run OpenSpec CLI acceptance probe with triage output.                                       | `scripts/run/run_spec_toolchain_probe.py`                                 |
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
| `python -m scripts.sync.update_design_doc_counts`                    | Update design-doc line counts in docs README and architecture overview.                     | `scripts/sync/update_design_doc_counts.py`                                |
| `python -m tools.data_map.scripts.run_local`                         | Cross-platform runner for local data map snapshots.                                         | `tools/data_map/scripts/run_local.py`                                     |
| `python -m tools.dolphinscheduler.flows.quant_daily_export`          | Export a fine-grained DolphinScheduler payload from PipelineSpec.                           | `tools/dolphinscheduler/flows/quant_daily_export.py`                      |

<!-- CLI-INVENTORY:END -->

---

## Runbook Index

Use these focused runbooks for exact commands by workflow.

- [Runbook: Environment Setup](#runbook-environment-setup): Environment bootstrap,
  dependency installs, and key flags.
- [Runbook: Policy + SSOT Gates](#runbook-policy--ssot-gates): Policy gates and direct SSOT checks.
- [Runbook: Tests + Docs + Quality](#runbook-tests--docs--quality): Tests, documentation publishing,
  and local code-quality gates.
- [Runbook: Architecture + Analysis](#runbook-architecture--analysis): Architecture graphs,
  dependency analysis, and security scans.
- [Runbook: Scenarios + IR](#runbook-scenarios--ir): Examples, scenarios, and
  IR/governance flows.
- [Runbook: Ops + Diagnostics](#runbook-ops--diagnostics): Smoke checks, tooling
  ops, and integration stack management.
- [Runbook: Benchmarks](#runbook-benchmarks): Benchmark execution and baseline
  management.
- [Runbook: Maintenance + Sync](#runbook-maintenance--sync): Maintenance routines
  and dependency/tooling sync tasks.
- [Runbook: justfile + CI](#runbook-justfile--ci): justfile shortcuts, packaging,
  and CI Docker equivalents.
- [Runbook: Governance Rollout + Closure](#runbook-governance-rollout-closure): phased
  rollout execution, evidence requirements, and hard no-residual closure gate.

---

## Runbook: Environment Setup

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Runbook Registry](runbook-registry.md)
- **Back**: [Runbook Registry](runbook-registry.md)
- **Up**: [Runbook Index](#runbook-index)

---

## Environment Setup

| ID      | Command                                                                                           | Purpose                                   | Outputs               | Notes                                                                                                                           |
| ------- | ------------------------------------------------------------------------------------------------- | ----------------------------------------- | --------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| ENV-00  | `python -m scripts.env.bootstrap_env --tool uv`                                                   | Print setup commands                      | stdout                | Use `--tool conda\|poetry\|pip\|all`; add `--apply` to execute. Optional: `--python`, `--venv-dir`, `--poetry-dir`.             |
| ENV-01  | `conda env create -f .config/tooling/conda/environment.yml`                                       | Create base dev env                       | conda env `di-effect` | Activate with `conda activate di-effect`.                                                                                       |
| ENV-02  | `uv venv var/venvs/dev`                                                                           | Create uv-managed venv                    | `var/venvs/dev/`      | Follow with `uv pip sync .config/requirements/requirements-dev.lock`.                                                           |
| ENV-03  | `uv pip sync .config/requirements/requirements-dev.lock`                                          | Sync dev deps via uv                      | venv site-packages    | Run inside `var/venvs/dev` or pass `--python`.                                                                                  |
| ENV-04  | `pip install -r .config/requirements/requirements-dev.txt`                                        | Baseline dev deps                         | venv site-packages    | Use when uv/conda are unavailable. Generated from pyproject SSOT (`tool.di_effect.dev_requirements`).                           |
| ENV-05  | `pip install -e packages/di-effect-dataeng[great_expectations]`                                   | Install Great Expectations adapter        | venv site-packages    | Optional data quality engine.                                                                                                   |
| ENV-06  | `pip install -e packages/di-effect-dataeng[soda]`                                                 | Install Soda Core adapter                 | venv site-packages    | Optional data quality engine.                                                                                                   |
| ENV-07  | `pip install -e packages/di-effect-governance[datahub]`                                           | Install DataHub governance adapter        | venv site-packages    | Requires DataHub for emit.                                                                                                      |
| ENV-08  | `pip install poetry`                                                                              | Install Poetry                            | venv site-packages    | Use when CI or local flows rely on Poetry.                                                                                      |
| ENV-09  | `poetry install --with dev`                                                                       | Install dev deps via Poetry               | project venv          | Run after ENV-08.                                                                                                               |
| ENV-10  | `pip install di-effect-core`                                                                      | Install core package                      | venv site-packages    | Use for consumer quick start.                                                                                                   |
| ENV-11  | `pip install di-effect-core[all]`                                                                 | Install core package with extras          | venv site-packages    | Optional capabilities.                                                                                                          |
| ENV-12  | `pip install -e packages/di-effect-core`                                                          | Editable core install                     | venv site-packages    | Run from repo root.                                                                                                             |
| ENV-13  | `pip install -e packages/di-effect-compat[immutables]`                                            | Install immutables fast path              | venv site-packages    | Optional MapBackend acceleration.                                                                                               |
| ENV-14  | `python -m venv var/venvs/dev`                                                                    | Create stdlib venv                        | `var/venvs/dev/`      | Activate before installing deps.                                                                                                |
| ENV-15  | `python -m pip install --upgrade pip`                                                             | Upgrade pip                               | venv site-packages    | Run inside the venv.                                                                                                            |
| ENV-17  | `pip install -r .config/requirements/requirements-optional-pydantic2.txt`                         | Install pydantic>=2 base optional deps    | venv site-packages    | Use ENV-18 when pydantic\<2 is required. Generated from pyproject (not SSOT).                                                   |
| ENV-17A | `pip install -r .config/requirements/requirements-optional-pydantic2-orchestration.txt`           | Install pydantic>=2 orchestration profile | venv site-packages    | Use a separate env from AI/LLM extras.                                                                                          |
| ENV-17B | `pip install -r .config/requirements/requirements-optional-pydantic2-governance.txt`              | Install pydantic>=2 governance profile    | venv site-packages    | Use a separate env from orchestration/AI extras.                                                                                |
| ENV-17C | `pip install -r .config/requirements/requirements-optional-pydantic2-db.txt`                      | Install pydantic>=2 db profile            | venv site-packages    | Use a separate env from orchestration/AI extras.                                                                                |
| ENV-17D | `pip install -r .config/requirements/requirements-optional-pydantic2-dataeng.txt`                 | Install pydantic>=2 dataeng profile       | venv site-packages    | Use a separate env from orchestration/AI extras. Rust may be required on Windows when dask-sql wheels are missing.              |
| ENV-18  | `pip install -r .config/requirements/requirements-optional-pydantic1.txt`                         | Install pydantic\<2 optional deps         | venv site-packages    | Use when pydantic2 is unavailable. Generated from pyproject (not SSOT).                                                         |
| ENV-19  | `python -m pip install pre-commit`                                                                | Install pre-commit                        | venv site-packages    | Optional tooling; pair with RUN-93/RUN-96.                                                                                      |
| ENV-20  | `winget install --id errata-ai.Vale -e --accept-package-agreements --accept-source-agreements`    | Install Vale CLI                          | system PATH           | macOS: `brew install vale`. Linux: install from the Vale release archive.                                                       |
| ENV-21  | `winget install --id OpenJS.NodeJS.LTS -e --accept-package-agreements --accept-source-agreements` | Install Node.js LTS                       | system PATH           | macOS: `brew install node`. Linux: install Node from your distro or NodeSource; pin to `.node-version` (24) with nvm/fnm/volta. |

---

## Environment Flags (Selected)

- `DI_EFFECT_DEFAULT_HOST`: default host for client connections in examples/tools when
  service-specific envs are unset.
- `DI_EFFECT_DEFAULT_BIND_HOST`: default bind host for local servers when service-specific envs are
  unset.
- `DI_EFFECT_DEFAULT_PORT`: default port for local servers when service-specific envs are unset.
- `DI_EFFECT_DIFF_BASE`: base ref for `run_changed_tests.py`.
- `DI_EFFECT_POLICY_MODE`: override policy mode (`fast`, `full`, `scheduled`).
- `DI_EFFECT_POLICY_CHANGED_ONLY`: set `0` to force full policy gates in CI templates.
- `DI_EFFECT_POLICY_DOCS_CHANGED_ONLY`: limit markdown/doc checks to changed markdown files.
- `DI_EFFECT_POLICY_MYPY_CHANGED_ONLY`: limit mypy to changed package Python files.
- `DI_EFFECT_POLICY_CLI_CHANGED_ONLY`: limit CLI smoke/completions checks to changed CLI targets.
- `DI_EFFECT_MODULE_LAYOUT_FULL`: set `1` to force full module layout scans.
- `DI_EFFECT_TEST_WORKERS`: override test worker count in `run_tests` (integer or `auto`).
- `DI_EFFECT_TEST_DURATIONS`: override `pytest --durations` in `run_tests` (integer).
- `DI_EFFECT_COV_EPSILON`: override coverage epsilon tolerance for `run_tests` (float).
- `DI_EFFECT_TEST_ADDOPTS`: override pytest addopts in `run_tests` (set empty to disable).
- `DI_EFFECT_RUN_PIP_AUDIT_TIMEOUT`: override pip-audit socket timeout (seconds).
- `DI_EFFECT_RUN_PIP_AUDIT_CACHE_DIR`: override pip-audit HTTP cache directory.
- `RICH_DISABLE`: set to `1` to disable Rich console output (forces stdlib logging). Recommended for
  non-TTY capture/CI.
- `HTTP_PROXY`/`HTTPS_PROXY`/`NO_PROXY`: proxy settings for pip-audit HTTP calls.
- `DI_EFFECT_CLI_SMOKE_JOBS`: override CLI smoke parallelism in `check_cli_smoke`.
- `DI_EFFECT_CLI_SMOKE_TIMEOUT`: default timeout (seconds) per CLI invocation in `check_cli_smoke`.
- `DI_EFFECT_CLI_SMOKE_VERSION`: set `0` to skip `--version` checks in `check_cli_smoke`.
- `DI_EFFECT_LIKEC4`: enable LikeC4 Mermaid generation in CI templates (default off).
- `DI_EFFECT_LIKEC4_CLEAN`: set `0` to keep LikeC4 outputs between runs.
- `DI_EFFECT_LIKEC4_REQUIRED`: set `1` to fail when LikeC4 is enabled but Node/npm is missing.
- `DI_EFFECT_PROPERTY_TESTS`: enable property tests (default off).
- `DI_EFFECT_IT_REAL`: enable real connector integration (also gates E2E runs).
- `DI_EFFECT_IT_DUCKDB_PATH`: DuckDB path for integration tests.
- `DI_EFFECT_IT_DOLPHINDB_URL`: DolphinDB URL for E2E runs.
- `DI_EFFECT_IR_CAS_ROOT`: override CAS root for IR artifacts (default `var/artifacts/ir-cas`).
- IR emission is always on for compile/export paths; there is no mode toggle.

---

## Runbook: Policy + SSOT Gates

- **Status**: Active
- **Last Updated**: 2026-03-20
- **Reference map**: [Runbook Registry](runbook-registry.md)
- **Back**: [Runbook Registry](runbook-registry.md)
- **Up**: [Runbook Index](#runbook-index)

---

## Policy + Quality Gates

| ID      | Command                                                          | Purpose                                                        | Outputs                                                                                         | Notes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| ------- | ---------------------------------------------------------------- | -------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RUN-01  | `python -m scripts.run.run_policy`                               | Full policy gate run (SSOT + deps + docs)                      | stdout                                                                                          | Use for release readiness and SSOT verification; add `--evidence-tag <tag>` to write `var/evidence/<tag>/policy-gates.log`. Use `--mode fast\|full\|scheduled` (or `--fast`) to select gates; `fast` implies changed-only with `--base`/`--head` and skips CLI `--version` smoke checks; `full` runs repo-wide doc/code lint and mypy; `scheduled` adds Sphinx linkcheck + external link checks. Add `--list` to preview the gate set without running (`--json` for machine-readable output). |
| RUN-02  | `python -m scripts.checks.check_dependency_consistency`          | Dependency version consistency gate                            | stdout                                                                                          | Ensures version specs exist and align across packages.                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| RUN-02B | `python -m scripts.checks.check_dependency_floor`                | Dependency floor gate                                          | stdout                                                                                          | Ensures requirements files specify minimum versions.                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| RUN-02C | `python -m scripts.checks.check_pyproject_layout`                | pyproject layout gate                                          | stdout                                                                                          | Ensures canonical section ordering and dependency grouping.                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| RUN-03  | `python -m scripts.checks.check_package_metadata`                | Package metadata consistency gate                              | stdout                                                                                          | Checks version/requires-python/license/readme/authors/build-system.                                                                                                                                                                                                                                                                                                                                                                                                                           |
| RUN-04  | `python -m scripts.checks.check_optional_dependencies`           | Optional dependency usage gate                                 | stdout                                                                                          | Verifies optional imports align with extras.                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| RUN-05  | `python -m scripts.checks.check_optional_extras`                 | Optional extras group gate                                     | stdout                                                                                          | Ensures SSOT/MECE optional groups.                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| RUN-06  | `python -m scripts.checks.check_py36_compat`                     | Python 3.6 syntax gate                                         | stdout                                                                                          | Validates compatibility with Python 3.6.                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| RUN-07  | `python -m scripts.checks.check_diff_coverage`                   | Diff coverage gate                                             | stdout                                                                                          | Requires `coverage.json`; uses `DI_EFFECT_DIFF_BASE` or upstream.                                                                                                                                                                                                                                                                                                                                                                                                                             |
| RUN-08  | `python -m scripts.checks.check_package_build_targets`           | Package build target consistency gate                          | stdout                                                                                          | Run after package renames or src layout changes; required before release.                                                                                                                                                                                                                                                                                                                                                                                                                     |
| RUN-09  | `python -m scripts.run.run_daily_snapshots --evidence-tag <tag>` | Daily evidence snapshot (policy + work-tracking + golden path) | `var/evidence/<tag>/` + `var/artifacts/golden_path/` + `var/artifacts/work_tracking/ops_cycle/` | Add `--include-work-tracking-ops-cycle` to run one `run_work_tracking_ops_cycle` batch in the same schedule chain (optional `--work-tracking-source-provider` / `--work-tracking-target-provider`); add `--work-tracking-run-master-switch-snapshot` only when drill snapshots are intended. Add `--include-examples` for data-platform PoCs; `--include-e2e` requires integration env; use `--snapshot-id` to align artifacts.                                                               |

---

## SSOT Checks (Direct)

RUN-01 executes the full gate set; use the commands below for targeted checks and maintenance.

| ID       | Command                                                                                     | Purpose                          | Outputs                                                                   | Notes                                                                                                                                                        |
| -------- | ------------------------------------------------------------------------------------------- | -------------------------------- | ------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| SSOT-01  | `python -m scripts.checks.check_doc_anchors`                                                | Doc anchor validation            | stdout                                                                    |                                                                                                                                                              |
| SSOT-02  | `python -m scripts.checks.check_doc_naming`                                                 | Doc naming validation            | stdout                                                                    |                                                                                                                                                              |
| SSOT-03  | `python -m scripts.checks.check_doc_registry`                                               | Doc registry validation          | stdout                                                                    |                                                                                                                                                              |
| SSOT-04  | `python -m scripts.checks.check_mermaid_label_len --root docs/ssot --max-len 18`            | Mermaid label lint               | stdout                                                                    |                                                                                                                                                              |
| SSOT-05  | `python -m scripts.checks.check_superseded_adr_refs`                                        | Superseded ADR ref scan          | stdout                                                                    |                                                                                                                                                              |
| SSOT-06  | `python -m scripts.checks.check_version_history`                                            | Version history lint             | stdout                                                                    |                                                                                                                                                              |
| SSOT-07  | `python -m scripts.checks.check_no_cjk`                                                     | CJK scan (SSOT)                  | stdout                                                                    |                                                                                                                                                              |
| SSOT-08  | `python -m scripts.lint.check_doc_links`                                                    | Doc link validation              | stdout                                                                    | Validates all markdown links and anchors (2700+ links).                                                                                                      |
| SSOT-08A | `python -m scripts.checks.check_doc_size`                                                   | Doc size monitoring              | stdout                                                                    | Checks document size limits (500/750 line thresholds).                                                                                                       |
| SSOT-08B | `python -m scripts.checks.check_doc_metrics`                                                | Doc metrics dashboard            | stdout + JSON                                                             | Generates comprehensive documentation metrics.                                                                                                               |
| SSOT-08C | `python -m scripts.checks.check_doc_format`                                                 | Doc format validation            | stdout                                                                    | Validates heading structure, lists, and formatting.                                                                                                          |
| SSOT-08D | `python -m scripts.maintenance.scan_placeholders --root docs/ssot`                          | Doc placeholder scan             | stdout                                                                    | Flags placeholder tokens outside template roots or code fences.                                                                                              |
| SSOT-08E | `python -m scripts.checks.check_guidelines_links`                                           | Guidelines link check            | stdout                                                                    | Flags unlinked rules/guidelines\*.md references outside docs/ (use `--include-var`).                                                                         |
| SSOT-09  | `python -m scripts.sync.update_design_doc_counts --check`                                   | Doc count check                  | stdout                                                                    | Drop `--check` to update counts.                                                                                                                             |
| SSOT-10  | `python -m scripts.checks.check_cli_framework`                                              | CLI framework lint               | stdout                                                                    | Ensures Typer-only CLIs.                                                                                                                                     |
| SSOT-10A | `python -m scripts.checks.check_cli_smoke`                                                  | CLI smoke help check             | stdout                                                                    | Runs `--help` (and `--version` when available) across CLIs.                                                                                                  |
| SSOT-10B | `python -m scripts.sync.sync_cli_inventory --check`                                         | CLI inventory check              | stdout                                                                    | Drop `--check` to update the runbook inventory block.                                                                                                        |
| SSOT-10C | `python -m di_effect_cli.doctor doctor plugins --check`                                     | CLI plugin check                 | stdout                                                                    | Fails if discovered plugins do not load or use reserved names.                                                                                               |
| SSOT-10D | `python -m scripts.checks.check_cli_completions`                                            | CLI completions check            | stdout                                                                    | Runs completion generation in `--check` mode when outputs exist; generates when missing.                                                                     |
| SSOT-10E | `python -m scripts.checks.check_cli_config`                                                 | CLI config wiring check          | stdout                                                                    | Ensures `--config`, `--config-section`, `--log-json`, and `apply_cli_options` usage.                                                                         |
| SSOT-10F | `python -m scripts.checks.check_plugin_manifest_schema`                                     | Plugin manifest schema gate      | stdout                                                                    | Validates schema format and core manifest validation rules.                                                                                                  |
| SSOT-11  | `python -m scripts.checks.validate_policy_registry`                                         | Policy registry lint             | stdout                                                                    |                                                                                                                                                              |
| SSOT-12  | `python -m scripts.generate.export_policy_registry_json`                                    | Export policy registry JSON      | `packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.json` |                                                                                                                                                              |
| SSOT-13  | `python -m scripts.checks.check_typevar_imports packages/di-effect-core/src/di_effect_core` | TypeVar import gate              | stdout                                                                    |                                                                                                                                                              |
| SSOT-14  | `python -m scripts.checks.check_compat_imports`                                             | Compat import gate               | stdout                                                                    |                                                                                                                                                              |
| SSOT-28  | `python -m scripts.checks.check_compat_public_api`                                          | Compat public export gate        | stdout                                                                    | Enforces direct exports in compat capability modules.                                                                                                        |
| SSOT-29  | `python -m scripts.sync.sync_ide_settings --check --ide-dir .config/ide/pycharm`            | IDE settings sync check          | stdout                                                                    | Ensures the tracked PyCharm template aligns with SSOT.                                                                                                       |
| SSOT-30  | `python -m scripts.checks.check_resource_script_locations`                                  | Resource script location gate    | stdout                                                                    | Ensures SQL/DDB scripts live under resource packs (tool allowlist applies).                                                                                  |
| SSOT-15  | `python -m scripts.checks.check_tier_dependencies`                                          | Tier dependency gate             | stdout                                                                    |                                                                                                                                                              |
| SSOT-16  | `python -m scripts.checks.check_internal_imports`                                           | Internal import gate             | stdout                                                                    |                                                                                                                                                              |
| SSOT-17  | `python -m scripts.checks.check_bom`                                                        | BOM and LF line-ending check     | stdout                                                                    |                                                                                                                                                              |
| SSOT-18  | `python -m scripts.checks.check_markdown_line_breaks`                                       | Markdown line-break lint         | stdout                                                                    | Flags trailing `\` line breaks and malformed SSOT metadata lists.                                                                                            |
| SSOT-19  | `python -m scripts.checks.check_markdown_format`                                            | Markdown format lint             | stdout                                                                    |                                                                                                                                                              |
| SSOT-20  | `python -m scripts.checks.check_noncanonical_artifact_paths`                                | Non-canonical artifact path lint | stdout                                                                    |                                                                                                                                                              |
| SSOT-21  | `python -m scripts.checks.check_pipeline_specs`                                             | Pipeline spec validation         | stdout                                                                    | Strict policy rules.                                                                                                                                         |
| SSOT-22  | `python -m scripts.checks.check_adr_metadata`                                               | ADR metadata consistency         | stdout                                                                    | Aligns Updated/Latest Version with Version History.                                                                                                          |
| SSOT-22A | `python -m scripts.checks.check_adr_code_links`                                             | ADR/code bidirectional link lint | stdout                                                                    | Validates symmetry between ADR-to-code and code-to-ADR mappings.                                                                                             |
| SSOT-23  | `python -m scripts.checks.check_root_artifacts`                                             | Root artifact guard              | stdout                                                                    | Fails if non-canonical root artifacts exist.                                                                                                                 |
| SSOT-24  | `python -m scripts.checks.check_tools_state`                                                | Tools state guard                | stdout                                                                    | Fails if tool state exists under `tools/`.                                                                                                                   |
| SSOT-25  | `python -m scripts.checks.check_markdown_structure`                                         | Markdown structure lint          | stdout                                                                    | Flags missing thematic breaks before H2, invalid table separators, inconsistent table column counts, and tables with >7 columns; escape `\|` in table cells. |
| SSOT-26  | `python -m scripts.checks.check_ssot_metadata`                                              | SSOT metadata lint               | stdout                                                                    | Requires metadata block after H1 with Status, Last Updated/Date, and Reference map.                                                                          |
| SSOT-27  | `python -m scripts.checks.check_var_layout`                                                 | var layout lint                  | stdout                                                                    | Fails if non-canonical entries exist under `var/`.                                                                                                           |

---

## Runbook: Tests + Docs + Quality

- **Status**: Active
- **Last Updated**: 2026-03-06
- **Reference map**: [Runbook Registry](runbook-registry.md)
- **Back**: [Runbook Registry](runbook-registry.md)
- **Up**: [Runbook Index](#runbook-index)

---

## Tests

| ID      | Command                                                             | Purpose                                 | Outputs                            | Notes                                                                                                                                                                                                                                                                            |
| ------- | ------------------------------------------------------------------- | --------------------------------------- | ---------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RUN-10  | `python -m scripts.run.run_tests`                                   | Default unit + integration run          | `var/reports/tests/`               | Emits `summary.json` + `summary.md`; pass extra pytest args after `--pytest-args`; add `--evidence-tag <tag>` for `var/evidence/<tag>/run-tests.log`.                                                                                                                            |
| RUN-11  | `python -m scripts.run.run_tests --fast`                            | Fast iteration (no coverage, maxfail=1) | `var/reports/tests/`               | Caps failures; disables coverage.                                                                                                                                                                                                                                                |
| RUN-11B | `python -m pytest -o addopts= --import-mode=importlib <path>`       | Focused pytest run without coverage     | stdout                             | Overrides repo `addopts` (coverage + fail-under) for quick local checks; keep for local iteration only.                                                                                                                                                                          |
| RUN-12  | `python -m scripts.run.run_changed_tests`                           | Diff-based selection                    | `var/reports/tests/`               | Uses `DI_EFFECT_DIFF_BASE` or `origin/master`; honors `.config/ci/test-impact-map.toml` when present; add `--evidence-tag <tag>` for `changed-tests.log` + nested test evidence.                                                                                                 |
| RUN-13  | `python -m scripts.run.run_matrix_tests`                            | Multi-Python matrix                     | `var/reports/tests/matrix/`        | Auto-discovers user-level conda envs (under `~/.conda/envs`); honors `di-effect-core` `requires-python`; set `DI_EFFECT_MATRIX_SYSTEM_CONDA=1` to include system conda roots; use `--envlist py312,py313` to limit; add `--evidence-tag <tag>` for `matrix-tests.log` + summary. |
| RUN-13A | `python -m scripts.run.run_matrix_tests --envlist py36,py37 --fast` | Py36/py37 smoke matrix                  | `var/reports/tests/matrix/`        | Fast mode uses no coverage + no report; add `--envlist` to override and `--evidence-tag <tag>` for `matrix-tests.log` + summary.                                                                                                                                                 |
| RUN-14  | `python -m scripts.run.run_mutation_tests`                          | Mutation tests (opt-in)                 | stdout                             | Requires `mutmut`; add `--evidence-tag <tag>` for `var/evidence/<tag>/mutation-tests.log`.                                                                                                                                                                                       |
| RUN-15  | `python -m scripts.run.run_tests --allure --allure-single-file`     | Tests + Allure report                   | `var/reports/tests/allure-report/` | Writes single-file `index.html`.                                                                                                                                                                                                                                                 |

---

## Docs + Publishing

| ID     | Command                                                                                        | Purpose         | Outputs                         | Notes                                                                                            |
| ------ | ---------------------------------------------------------------------------------------------- | --------------- | ------------------------------- | ------------------------------------------------------------------------------------------------ |
| RUN-16 | `python -m scripts.run.run_docs`                                                               | Build docs site | `var/artifacts/docs/html/`      | Wraps Sphinx; install toolchain with `python -m pip install -e "packages/di-effect-core[docs]"`. |
| RUN-17 | `python -m scripts.run.run_docs --builder linkcheck --output-dir var/artifacts/docs/linkcheck` | Docs link check | `var/artifacts/docs/linkcheck/` | Writes `output.txt` under the output dir.                                                        |

---

## Code Quality (Local)

| ID      | Command                                                                                                                                      | Purpose                                                           | Outputs                                        | Notes                                                                                                                                                                                                                         |
| ------- | -------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- | ---------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RUN-90  | `python -m scripts.run.run_mypy`                                                                                                             | Type check (mypy)                                                 | stdout                                         | Uses `pyproject.toml` config (Python 3.6 target); supports `DI_EFFECT_MYPY_PYTHON`, `DI_EFFECT_MYPY_DAEMON`, and `--daemon/--no-daemon`.                                                                                      |
| RUN-90A | `python -m scripts.run.run_ty`                                                                                                               | Supplemental type check (`ty`)                                    | stdout                                         | Runs `ty check` with `pyproject.toml` (`[tool.ty.environment]`) settings; defaults to changed package Python files when no paths are passed; requires Python 3.8+ (auto-skip on older runtimes).                              |
| RUN-90B | `python -m scripts.checks.check_ty_baseline`                                                                                                 | Ty baseline integrity + no-growth policy                          | stdout                                         | Validates baseline schema/order/duplicates and blocks baseline growth by default; use `DI_EFFECT_ALLOW_TY_BASELINE_INCREASE=1` only for intentional temporary expansion.                                                      |
| RUN-90C | `python -m scripts.maintenance.plan_ty_debt_waves`                                                                                           | Generate ty debt-remediation wave plan                            | `var/reports/quality/ty-baseline-wave-plan.*`  | Produces deterministic wave batching by package+rule from the tracked ty baseline; add `--check` to verify freshness; use `--wave-target` and `--max-waves` to tune rollout granularity.                                      |
| RUN-91  | `python -m ruff check packages scripts tests examples tools docs conftest.py sitecustomize.py`                                               | Repo lint (ruff)                                                  | stdout                                         | Requires Python 3.7+.                                                                                                                                                                                                         |
| RUN-92  | `python -m ruff format --check packages scripts tests examples tools docs conftest.py sitecustomize.py`                                      | Repo format check (ruff)                                          | stdout                                         | Requires Python 3.7+. Use `python -m ruff format ...` to auto-format.                                                                                                                                                         |
| RUN-94  | `python -m scripts.run.run_tests --pytest-args "--cov=packages/di-effect-core/src --cov-report=html"`                                        | Core coverage report                                              | `var/reports/tests/`                           | Produces `htmlcov/` under `var/reports/tests/`.                                                                                                                                                                               |
| RUN-95  | `python -m scripts.checks.check_module_layout`                                                                                               | Module layout lint (docstring/import/`__all__`/ordering/dividers) | stdout                                         | Best-effort scan for packages/, tests/, scripts/, tools/, examples/. Enforces top-level docstrings for scripts/tools/examples. RUN-01 uses changed-only by default; set `DI_EFFECT_MODULE_LAYOUT_FULL=1` to force full scans. |
| RUN-99  | `python -m scripts.run.run_vale --include-ssot`                                                                                              | Docs prose lint (vale)                                            | stdout                                         | Uses `.config/lint/prose/vale.ini`; requires Vale CLI; add `--changed-only` + `--base/--head` to lint only changed docs.                                                                                                      |
| RUN-100 | `python -m scripts.run.run_vale --include-ssot --refresh-baseline`                                                                           | Refresh Vale baseline                                             | `rules/lint/baselines/vale-baseline.json`      | Cadence: monthly or after large doc edits; shrink baseline each cycle.                                                                                                                                                        |
| RUN-101 | `python -m pydoclint.main --config pyproject.toml --baseline rules/lint/baselines/pydoclint-baseline.json --generate-baseline true packages` | Refresh pydoclint baseline                                        | `rules/lint/baselines/pydoclint-baseline.json` | Cadence: monthly or after docstring refactors; reduce baseline steadily.                                                                                                                                                      |

---

## Runbook: Architecture + Analysis

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Runbook Registry](runbook-registry.md)
- **Back**: [Runbook Registry](runbook-registry.md)
- **Up**: [Runbook Index](#runbook-index)

---

## Architecture + Analysis

| ID      | Command                                                           | Purpose                               | Outputs                                       | Notes                                                                                                                                                                             |
| ------- | ----------------------------------------------------------------- | ------------------------------------- | --------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RUN-43  | `python -m scripts.run.run_import_linter`                         | Import boundary checks                | stdout                                        | Uses `.config/lint/python/import-linter.ini`; cache in `var/cache/import-linter`; add `--contract` to scope.                                                                      |
| RUN-44  | `python -m scripts.run.run_grimp -- di_effect_core`               | Import graph export (JSON + optional) | `var/artifacts/diagrams/grimp/`               | Add `--mermaid <path>` or `--graphviz <path>`; cache in `var/cache/grimp`.                                                                                                        |
| RUN-45  | `python -m scripts.run.run_pyreverse -- di_effect_core`           | Package/class diagrams (Mermaid)      | `var/artifacts/diagrams/pyreverse/`           | Default format is Mermaid (`--format mmd`); requires pylint.                                                                                                                      |
| RUN-46  | `python -m scripts.run.run_pydeps -- packages/di-effect-core/src` | Module dependency graph (DOT)         | `var/artifacts/diagrams/pydeps/pydeps.dot`    | Use `--render` to emit SVG/PNG; `--max-bacon` limits depth.                                                                                                                       |
| RUN-47  | `python -m scripts.run.run_pyan -- packages/di-effect-core/src`   | Call graph export (DOT/SVG/HTML)      | `var/artifacts/diagrams/pyan/`                | Use `--format svg` or `--format html` to render.                                                                                                                                  |
| RUN-48  | `python -m scripts.run.run_bandit`                                | Security static analysis              | stdout                                        | Defaults to `packages/`; use `--targets scripts` for script scans.                                                                                                                |
| RUN-49  | `python -m scripts.run.run_pip_audit`                             | Dependency vulnerability audit        | stdout                                        | Requires network access to advisories; add `--timeout` or `--progress-spinner off` for slow networks; add `--changed-only` + `--base/--head` to skip when dependencies unchanged. |
| RUN-49A | `python -m scripts.run.run_docstr_coverage`                       | Docstring coverage                    | `var/reports/quality/docstr-coverage.txt`     | Uses `.config/lint/python/docstr-coverage.yaml`.                                                                                                                                  |
| RUN-50  | `python -m scripts.run.run_architecture_graphs`                   | Architecture graph pack               | `var/artifacts/diagrams/` + summary JSON      | Runs LikeC4, Import Linter, Grimp, Pydeps, Pyan, Pyreverse; add `--continue-on-error` to keep going; add `--changed-only` + `--base/--head` to skip when no relevant changes.     |
| RUN-50A | `python -m scripts.run.run_public_api_inventory`                  | Public API inventory                  | `var/reports/architecture/api-inventory.json` | Defaults to core/compat/stdlib; add `--targets` to extend; add `--changed-only` + `--base/--head` to skip when no relevant changes.                                               |

---

## Runbook: Scenarios + IR

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Runbook Registry](runbook-registry.md)
- **Back**: [Runbook Registry](runbook-registry.md)
- **Up**: [Runbook Index](#runbook-index)

---

## Examples + Scenarios

| ID      | Command                                                             | Purpose                                     | Outputs                           | Notes                                                                                                                                                              |
| ------- | ------------------------------------------------------------------- | ------------------------------------------- | --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| RUN-20  | `python -m scripts.run.run_examples`                                | Core example sweep                          | stdout                            | Uses repo `PYTHONPATH`; add `--verbose-output` to print it; add `--evidence-tag <tag>` for `var/evidence/<tag>/examples.log`.                                      |
| RUN-21  | `python -m scripts.run.run_data_platform_examples`                  | Data platform PoCs                          | stdout + `var/` outputs           | Add `--include-e2e` for quant daily flow; use `--evidence-tag <tag>` to snapshot logs in `var/evidence/<tag>/data-platform-examples.log` (JSON summary alongside). |
| RUN-21A | `python -m scripts.run.run_data_platform_golden_path --run-id <id>` | Data platform golden path (fundamental PIT) | `var/artifacts/golden_path/<id>/` | Use `--artifacts-dir` to override base; add `--clean` to reset run dir; add `--evidence-tag <tag>` for `var/evidence/<tag>/data-platform-golden-path.log`.         |
| RUN-22  | `python -m scripts.run.run_wsgi_service --smoke-test`               | WSGI example smoke                          | stdout                            | Uses `--port 0` by default; add `--evidence-tag <tag>` for `var/evidence/<tag>/wsgi-service.log`.                                                                  |
| RUN-23  | `python -m scripts.run.run_wsgi_service`                            | Run WSGI example service                    | stdout                            | Use `--smoke-test` for smoke (RUN-22); add `--evidence-tag <tag>` for `var/evidence/<tag>/wsgi-service.log`.                                                       |
| RUN-80  | `python -m <module>`                                                | Run a single module entrypoint              | stdout                            | Use modules under `examples.core`, `examples.data_platform`, or a CLI module such as `pipeline_runner`.                                                            |

---

## IR + Governance

| ID     | Command                                                                                | Purpose                         | Outputs                           | Notes                                                                                            |
| ------ | -------------------------------------------------------------------------------------- | ------------------------------- | --------------------------------- | ------------------------------------------------------------------------------------------------ |
| RUN-84 | `python -m scripts.run.run_data_platform_examples`                                     | Emit IR artifacts               | stdout + `var/` outputs           | Add `--evidence-tag <tag>` to capture logs; use `DI_EFFECT_IR_CAS_ROOT` to redirect CAS storage. |
| RUN-85 | `python -m scripts.run.run_data_platform_golden_path --run-id <id>`                    | Emit IR artifacts (golden path) | `var/artifacts/golden_path/<id>/` | Add `--evidence-tag <tag>` to capture logs; use `DI_EFFECT_IR_CAS_ROOT` to redirect CAS storage. |
| RUN-86 | `python -m scripts.run.run_tests --pytest-args "tests/unit/di_effect_data/test_ir.py"` | IR unit tests                   | `var/reports/tests/`              | Uses the standard test runner; add `--evidence-tag <tag>` to capture logs.                       |

---

## Runbook: Ops + Diagnostics

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Runbook Registry](runbook-registry.md)
- **Back**: [Runbook Registry](runbook-registry.md)
- **Up**: [Runbook Index](#runbook-index)

---

## Smoke + Diagnostics

| ID     | Command                                          | Purpose                | Outputs | Notes                                                                           |
| ------ | ------------------------------------------------ | ---------------------- | ------- | ------------------------------------------------------------------------------- |
| RUN-24 | `python -m scripts.smoke.smoke_dataframe_io`     | Dataframe IO smoke     | stdout  | Requires `DI_EFFECT_SMOKE_ENABLE=1`.                                            |
| RUN-25 | `python -m scripts.smoke.smoke_connectors`       | Connector smoke tests  | stdout  | Requires `DI_EFFECT_SMOKE_ENABLE=1`; needs integration env for real connectors. |
| RUN-34 | `python -m scripts.smoke.smoke_artifact_hygiene` | Artifact hygiene smoke | stdout  | Fails if non-canonical root artifacts exist.                                    |

---

## Ops + Tooling

| ID     | Command                                                            | Purpose                                | Outputs                      | Notes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| ------ | ------------------------------------------------------------------ | -------------------------------------- | ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RUN-26 | `python -m scripts.ops.airflow_ops pause --dag-id <dag_id>`        | Airflow DAG operations                 | stdout                       | Actions: pause/unpause/trigger/clean; supports `--compose-file`, `--db-path`, `--db-url`, `--logs-dir`, `--logical-date`, `--conf`, `--replace`, `--wait`, `--wait-states`, `--wait-timeout`, `--wait-interval`, `--check-artifacts`, `--artifacts-dir`, `--artifacts-files`, `--artifacts-mode`; `clean` reads the container DB URL when non-sqlite, and adds `--dry-run`, `--states`, `--skip-runs`, `--skip-logs`. Use UTC or an explicit offset for `--logical-date` on non-UTC hosts to avoid `Logical date is in future`. |
| RUN-27 | `docker network create tools_default`                              | Create shared tools network            | stdout                       | Ignore the error if the network already exists.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| RUN-28 | `docker compose -f tools/airflow/docker-compose.airflow.yml up -d` | Bring up local Airflow stack           | stdout                       | Use `down` to stop; requires Docker; start RUN-33 for Postgres (Airflow metadata) + MySQL (`mysql-bootstrap` creates `admin`/`app` users); if Postgres shows `pg_filenode.map` checksum errors, stop Airflow + Postgres, reset `var/tools/integration/postgres`, and rerun RUN-33 + RUN-28.                                                                                                                                                                                                                                     |
| RUN-29 | `docker exec di-effect-airflow airflow dags <action> <dag_id>`     | Airflow DAG CLI action                 | stdout                       | Actions: pause/unpause/trigger; use `airflow dags list --local` for unique DAG listing (serialized versions may show duplicates).                                                                                                                                                                                                                                                                                                                                                                                               |
| RUN-33 | `docker compose -f tools/<compose_file> up -d`                     | Bring up optional tool stack           | stdout                       | Use `down` to stop; requires Docker.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| RUN-35 | `python -m tools.data_map.scripts.run_local`                       | Generate data map overrides + snapshot | `var/tools/data_map/`        | Uses `DI_EFFECT_DATA_MAP_*`; add `--serve` to start the API (requires `uvicorn`, see `tools/data_map/requirements.txt`).                                                                                                                                                                                                                                                                                                                                                                                                        |
| RUN-36 | `python -m tools.data_map.scripts.run_local --serve --port 8000`   | Run local data map API                 | `var/tools/data_map/`        | Uses `var/tools/data_map/data_map.json` unless `--data-map-path` or `DI_EFFECT_DATA_MAP_PATH` is set.                                                                                                                                                                                                                                                                                                                                                                                                                           |
| RUN-37 | `python -m scripts.generate.generate_completions`                  | Generate shell completions for CLIs    | `var/artifacts/completions/` | Use `--shell bash`/`--shell zsh` (repeatable) and `--check` for validation.                                                                                                                                                                                                                                                                                                                                                                                                                                                     |

---

## Integration Stack

| ID     | Command                                                                                                                                                                         | Purpose                    | Outputs              | Notes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------- | -------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RUN-40 | `python -m scripts.run.run_integration_stack up`                                                                                                                                | Bring up integration stack | stdout               | Actions: `up\|down\|ps\|logs`; add `--auto-down` to teardown after action; use `--profile heavy` for MSSQL/DolphinDB; stack reads `.config/env/integration/.env.integration.local` when present (fallback `.config/env/integration/.env.integration.example`); set `MSSQL_IMAGE` to override the default SQL Server image (use a local mirror if MCR is blocked), `MSSQL_MEMORY_LIMIT_MB` to tune memory, and `MSSQL_DATA_DIR` to override the default named volume (host mounts on WSL/NTFS can crash SQL Server); add `--evidence-tag <tag>` for `var/evidence/<tag>/integration-stack.log`. |
| RUN-41 | `python -m scripts.run.run_integration_suite`                                                                                                                                   | Stack + integration suite  | `var/reports/tests/` | Runs tests against the stack; reads `.config/env/integration/.env.integration.local` when present (see `.config/env/integration/.env.integration.example`); set `DI_EFFECT_IT_REAL=1` for real connectors and `DI_EFFECT_IT_SKIP_MSSQL=1` if MSSQL is unavailable; add `--evidence-tag <tag>` for `integration-suite.log` + nested test evidence.                                                                                                                                                                                                                                              |
| RUN-42 | `docker compose -f tools/integration/docker-compose.integration.yml up -d mysql && docker compose -f tools/integration/docker-compose.integration.yml run --rm mysql-bootstrap` | Recreate MySQL users       | stdout               | Use when Airflow/E2E reports `Access denied for user 'app'`; ensures `admin` + bootstrap users exist. Override `MYSQL_*` and `MYSQL_BOOTSTRAP_USERS` if you use custom credentials.                                                                                                                                                                                                                                                                                                                                                                                                            |

---

## Runbook: Benchmarks

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Runbook Registry](runbook-registry.md)
- **Back**: [Runbook Registry](runbook-registry.md)
- **Up**: [Runbook Index](#runbook-index)

---

## Benchmarks

| ID      | Command                                           | Purpose                                   | Outputs                      | Notes                                                                            |
| ------- | ------------------------------------------------- | ----------------------------------------- | ---------------------------- | -------------------------------------------------------------------------------- |
| RUN-38  | `python -m scripts.run.run_benchmarks`            | Run pytest benchmarks with repo defaults. | `var/benchmarks/latest.json` | Uses repo defaults for pytest-benchmark storage under `var/benchmarks`.          |
| RUN-39  | `python -m scripts.benchmarks.baseline save <id>` | Save benchmark baseline snapshot.         | `var/benchmarks/.baseline/`  | Requires `latest.json`; updates `current.json` to point at the saved baseline.   |
| RUN-39A | `python -m scripts.benchmarks.compare --fail`     | Compare benchmarks against baseline.      | stdout                       | Requires `var/benchmarks/.baseline/current.json`; exits non-zero on regressions. |

---

## Runbook: Maintenance + Sync

- **Status**: Active
- **Last Updated**: 2026-03-18
- **Reference map**: [Runbook Registry](runbook-registry.md)
- **Back**: [Runbook Registry](runbook-registry.md)
- **Up**: [Runbook Index](#runbook-index)

---

## Maintenance

| ID      | Command                                                                             | Purpose                                        | Outputs                                                               | Notes                                                                                                                                                                                                                                                                                                                                                                                                       |
| ------- | ----------------------------------------------------------------------------------- | ---------------------------------------------- | --------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RUN-50  | `python -m scripts.maintenance.normalize_var_layout --apply`                        | Normalize `var/` layout                        | `var/`                                                                | Moves non-canonical paths into the canonical tree; drop `--apply` for dry-run.                                                                                                                                                                                                                                                                                                                              |
| RUN-51  | `python -m scripts.maintenance.clean_artifacts --apply --include-var`               | Remove non-canonical artifacts                 | stdout                                                                | Use `--include-tools` when cleaning tool state; also removes tool caches (for example, `tools/**/__pycache__`); drop `--apply` for dry-run.                                                                                                                                                                                                                                                                 |
| RUN-52  | `python -m scripts.maintenance.normalize_tools_state --apply`                       | Normalize tool state                           | `var/tools/`                                                          | Moves tool runtime state from `tools/` into `var/tools/` (dry-run by default).                                                                                                                                                                                                                                                                                                                              |
| RUN-53  | `python -m scripts.maintenance.autonomous_evolve --profile daily`                   | Unattended auto-repair and evolution cycle     | `var/evidence/<tag>/`                                                 | Profiles: daily, weekly, full; use `--evidence-tag <tag>` for evidence; add `--commit` to auto-commit changes; pass `--clean-artifacts` to prune non-canonical artifacts; docs-enabled sync now uses canonical `run_markdown_format` (single writer) plus `normalize_line_endings`; writes `assumptions.json` when defaults are applied; add `--fail-on-revisit` to fail when unresolved assumptions exist. |
| RUN-53A | `python -m scripts.maintenance.discover_refactor_opportunities`                     | Discover refactor opportunities                | `var/artifacts/refactor/opportunities.{json,md}`                      | Ranks opportunities from module-size drift, legacy coordination churn signals, quality trend failures, and coverage hotspots; marks destructive candidates and emits lane recommendations.                                                                                                                                                                                                                  |
| RUN-53B | `python -m scripts.maintenance.sync_refactor_opportunity_tasks --apply`             | Sync refactor opportunities into control-plane | `var/artifacts/refactor/opportunity_tasks.json`                       | Converts top-ranked refactor opportunities into control-plane tasks with create/reopen dedupe semantics; use dry-run by dropping `--apply`.                                                                                                                                                                                                                                                                 |
| RUN-53C | `python -m scripts.maintenance.run_destructive_refactor_lane --evidence-tag <tag>`  | Execute destructive refactor lane              | `var/evidence/<tag>/destructive-refactor-lane-summary.json`           | Requires creative charter (`creative_charter.md`) and enforces MCP stage gates; add `--execute-commit` to run guarded commit after release gate.                                                                                                                                                                                                                                                            |
| RUN-54  | `python -m scripts.maintenance.summarize_assumptions --path var/evidence`           | Summarize assumption logs                      | stdout                                                                | Use `--output var/artifacts/assumptions/summary.txt` to persist; add `--fail-on-revisit` to fail when `revisit=true` entries exist.                                                                                                                                                                                                                                                                         |
| RUN-55  | `python -m scripts.maintenance.generate_docs_toctree`                               | Generate docs toctree for linkcheck            | `docs/_generated/all_docs.rst`                                        | Runs a full docs scan and writes the linkcheck input file.                                                                                                                                                                                                                                                                                                                                                  |
| RUN-56  | `python -m scripts.maintenance.normalize_markdown_eof`                              | Normalize trailing blank lines in Markdown     | updated files                                                         | Add `--check` to report files without editing.                                                                                                                                                                                                                                                                                                                                                              |
| RUN-56A | `python -m scripts.maintenance.update_doc_auto_blocks`                              | Update auto-generated doc blocks               | updated files                                                         | Reads `.config/tooling/docs/governance.toml`; add `--check` to verify without editing.                                                                                                                                                                                                                                                                                                                      |
| RUN-56B | `python -m scripts.checks.check_doc_freshness`                                      | Check documentation freshness                  | stdout                                                                | Signal-driven; uses `.config/tooling/docs/governance.toml` (add `--all` for full scan).                                                                                                                                                                                                                                                                                                                     |
| RUN-56C | `python -m scripts.maintenance.normalize_markdown_reference_breaks`                 | Normalize reference line breaks                | updated files                                                         | Converts header/footer reference guidance into list items; add `--check` to verify only.                                                                                                                                                                                                                                                                                                                    |
| RUN-56D | `python -m scripts.run.run_markdown_format --include-ssot`                          | Canonical markdown formatting                  | updated files                                                         | Canonical single-writer markdown formatter for docs/ssot and related markdown; add `--check` to verify only; pass explicit paths to scope.                                                                                                                                                                                                                                                                  |
| RUN-56E | `python -m scripts.maintenance.normalize_line_endings`                              | Normalize LF line endings                      | updated files                                                         | Normalizes CRLF to LF for text files and strips UTF-8 BOMs; add `--check` to verify only; pass paths to scope.                                                                                                                                                                                                                                                                                              |
| RUN-56F | `python -m scripts.maintenance.classify_doc_changes`                                | Classify Markdown change types                 | `var/reports/docs/doc-change-classifier.json`                         | Compares Markdown changes vs git base (default `HEAD`) to label format-only vs content updates; add `--base <ref>`, `--output-md`, or pass paths to scope.                                                                                                                                                                                                                                                  |
| RUN-57  | `python -m scripts.maintenance.normalize_markdown_thematic_breaks`                  | Normalize Markdown thematic breaks             | updated files                                                         | Normalizes thematic breaks to `---`; add `--check` to report only.                                                                                                                                                                                                                                                                                                                                          |
| RUN-58  | `python -m di_effect_tooling.tools.likec4 -- gen mermaid --cwd tools/likec4/models` | Generate LikeC4 Mermaid diagrams               | `var/artifacts/likec4`                                                | Wrapper defaults `--outdir` to `var/artifacts/likec4`; set `DI_EFFECT_LIKEC4_CLEAN=0` to keep outputs.                                                                                                                                                                                                                                                                                                      |
| RUN-59  | `python -m scripts.run.run_compliance_report`                                       | Generate format compliance report              | `var/reports/compliance/format-compliance.json`                       | Add `--check` for verification only; add `--evidence-tag <tag>` for `var/evidence/<tag>/compliance-report.log`.                                                                                                                                                                                                                                                                                             |
| RUN-59A | `python -m scripts.maintenance.diff_compliance_report --baseline <path>`            | Diff compliance reports                        | `var/reports/compliance/format-compliance-diff.json`                  | Use `--current/--output` to override paths; add `--check` for verification only; add `--fail-on-new` to fail on new violations.                                                                                                                                                                                                                                                                             |
| RUN-59B | `python -m scripts.maintenance.format_migration_audit`                              | Generate format migration backlog              | `var/reports/compliance/format-migration-audit.json`                  | Writes JSON + Markdown backlog; add `--check` for verification only; use `--output`/`--output-md` to override paths; add `--path <rel>` to scope and `--owner <owner>` for CODEOWNERS filters; cadence: monthly or before release.                                                                                                                                                                          |
| RUN-59C | `python -m scripts.checks.check_format_template_schema`                             | Validate format template schema                | `var/reports/compliance/format-template-schema.json`                  | Add `--check` to validate report freshness without writing; fails on invalid templates.                                                                                                                                                                                                                                                                                                                     |
| RUN-60  | `python -m scripts.sync.sync_format_selection_guide`                                | Sync format selection JSON allowlist table     | `docs/guides/reference/format-selection-guide.md`                     | Add `--check` for verification only.                                                                                                                                                                                                                                                                                                                                                                        |
| RUN-70  | `python -m scripts.run.run_work_tracking_stability_window`                          | Evaluate cutover stability window              | `var/artifacts/work_tracking/stability_window/{latest,index,archive}` | Optionally executes one daily reconcile snapshot and evaluates recent N runs (`required_runs` + `max_allowed_drift`) to emit `pass/blocked` readiness verdict.                                                                                                                                                                                                                                              |
| RUN-71  | `python -m scripts.run.run_work_tracking_master_switch_drill`                       | Run master switch drill (forward+rollback)     | `var/artifacts/work_tracking/master_switch_drill/*.json`              | Executes `provider_status + dual_track_reconcile + state_mirror` for forward and rollback lanes in one bundle report; supports `--allow-drift`, `--continue-on-failure`, and optional pre/post `run_work_tracking_cutover_dry_run`.                                                                                                                                                                         |

Default flags:

- RUN-53: `--profile daily --evidence-tag auto_daily --fail-on-revisit`
- RUN-54: `--path var/evidence --output var/artifacts/assumptions/summary.txt --fail-on-revisit`

Example (daily):

```bash
python -m scripts.maintenance.autonomous_evolve --profile daily --evidence-tag auto_daily --fail-on-revisit
python -m scripts.maintenance.summarize_assumptions --path var/evidence --output var/artifacts/assumptions/summary.txt --fail-on-revisit
```

---

## Dependency + Tooling Sync

| ID     | Command                                                           | Purpose                                      | Outputs                                                                                                                                                                                                                                                                                                                                                                                                    | Notes                                                                                                                                                                                                                                                                                                 |
| ------ | ----------------------------------------------------------------- | -------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RUN-61 | `python -m scripts.generate.generate_dev_requirements`            | Regenerate dev requirements list             | `.config/requirements/requirements-dev.txt`                                                                                                                                                                                                                                                                                                                                                                | SSOT: `pyproject.toml` (`tool.di_effect.dev_requirements`). Add `--include-internal` to include internal packages.                                                                                                                                                                                    |
| RUN-62 | `python -m scripts.sync.sync_tooling_lists`                       | Sync tooling package lists                   | `pyproject.toml`                                                                                                                                                                                                                                                                                                                                                                                           | Syncs package/module lists plus Python targets from `tool.di_effect.python` into `tool.coverage.run.source`, `tool.mypy.{python_version,files}`, `tool.ty.environment.python-version`, `tool.ruff.target-version`, and `tool.ruff.lint.isort.known-first-party`; add `--check` for verification only. |
| RUN-63 | `python -m scripts.generate.generate_optional_requirement_groups` | Regenerate optional requirement groups       | `.config/requirements/requirements-optional-pydantic1.txt`, `.config/requirements/requirements-optional-pydantic2.txt`, `.config/requirements/requirements-optional-pydantic2-orchestration.txt`, `.config/requirements/requirements-optional-pydantic2-governance.txt`, `.config/requirements/requirements-optional-pydantic2-db.txt`, `.config/requirements/requirements-optional-pydantic2-dataeng.txt` | SSOT: pyproject.toml (project.optional-dependencies). Add `--check` for verification only.                                                                                                                                                                                                            |
| RUN-64 | `python -m scripts.generate.generate_policy_appendix`             | Regenerate policy appendix                   | `docs/guides/data-platform/appendix.md`                                                                                                                                                                                                                                                                                                                                                                    | Local-only update from the in-repo policy registry.                                                                                                                                                                                                                                                   |
| RUN-65 | `python -m scripts.sync.sync_package_metadata_policy`             | Sync package metadata extras tables          | `docs/guides/reference/package-metadata-policy.md`                                                                                                                                                                                                                                                                                                                                                         | Add `--check` for verification only.                                                                                                                                                                                                                                                                  |
| RUN-66 | `python -m scripts.sync.sync_package_metadata`                    | Sync package metadata fields                 | `packages/*/pyproject.toml`                                                                                                                                                                                                                                                                                                                                                                                | Add `--check` for verification only.                                                                                                                                                                                                                                                                  |
| RUN-67 | `python -m scripts.sync.sync_package_build_targets`               | Sync package build targets                   | `packages/*/pyproject.toml`                                                                                                                                                                                                                                                                                                                                                                                | Run after package/module renames; add `--check` for verification only.                                                                                                                                                                                                                                |
| RUN-68 | `python -m scripts.generate.generate_package_requirements`        | Generate package requirements.txt files      | `packages/*/requirements.txt`                                                                                                                                                                                                                                                                                                                                                                              | SSOT: packages/\*/pyproject.toml (project.dependencies). Add `--package <name>` to scope; add `--check` for verification only.                                                                                                                                                                        |
| RUN-69 | `python -m scripts.generate.generate_pyproject_layout`            | Generate canonical package pyproject layouts | `packages/*/pyproject.toml`                                                                                                                                                                                                                                                                                                                                                                                | Add `--package <name>` to scope; add `--check` for verification only.                                                                                                                                                                                                                                 |

---

## Runbook: justfile + CI

- **Status**: Active
- **Last Updated**: 2026-03-23
- **Reference map**: [Runbook Registry](runbook-registry.md)
- **Back**: [Runbook Registry](runbook-registry.md)
- **Up**: [Runbook Index](#runbook-index)

---

## justfile Shortcuts

`just` targets are convenience aliases. For gate/test/CI commands, Docker gate execution is the
default policy (`gate-dev` baseline, with lane-specific routing to `gate-ci`, `gate-docs`, and
`gate-security`).
`justfile` is the preferred task-runner surface.
Docker gate compose/project defaults are resolved by `justfile` from
`packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack_defaults.py`, so operator-facing
docs should prefer `just` commands over raw `docker compose --project-name ... -f ...` copies.

| ID      | Command                            | Purpose                                | Outputs                                                                                                                                                                                                                                                                                                                                                                                                                                                        | Notes                                                                                                                                                                                      |
| ------- | ---------------------------------- | -------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| RUN-70  | `just policy`                      | justfile policy gate                   | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Wraps RUN-01.                                                                                                                                                                              |
| RUN-71  | `just test`                        | justfile test suite                    | `var/reports/tests/`                                                                                                                                                                                                                                                                                                                                                                                                                                           | Wraps RUN-10.                                                                                                                                                                              |
| RUN-71A | `just test-changed`                | Diff-based test selection              | `var/reports/tests/`                                                                                                                                                                                                                                                                                                                                                                                                                                           | Wraps RUN-12 (changed tests).                                                                                                                                                              |
| RUN-71B | `just test-changed-fast`           | Diff-based test selection (fast)       | `var/reports/tests/`                                                                                                                                                                                                                                                                                                                                                                                                                                           | Wraps RUN-12 with `--fast`.                                                                                                                                                                |
| RUN-72  | `just lock`                        | Regenerate all lockfiles               | `.config/requirements/requirements-dev.lock`, `.config/requirements/requirements-optional-pydantic1.lock`, `.config/requirements/requirements-optional-pydantic2.lock`, `.config/requirements/requirements-optional-pydantic2-orchestration.lock`, `.config/requirements/requirements-optional-pydantic2-governance.lock`, `.config/requirements/requirements-optional-pydantic2-db.lock`, `.config/requirements/requirements-optional-pydantic2-dataeng.lock` | Uses uv with a pinned Python version; dataeng uses `PYTHON_DATAENG_LOCK` (default 3.12).                                                                                                   |
| RUN-73  | `just lock-optional`               | Generate optional lockfiles            | `.config/requirements/requirements-optional-pydantic1.lock`, `.config/requirements/requirements-optional-pydantic2.lock`, `.config/requirements/requirements-optional-pydantic2-orchestration.lock`, `.config/requirements/requirements-optional-pydantic2-governance.lock`, `.config/requirements/requirements-optional-pydantic2-db.lock`, `.config/requirements/requirements-optional-pydantic2-dataeng.lock`                                               | Runs pydantic splits + pydantic2 profiles; dataeng uses `PYTHON_DATAENG_LOCK` (default 3.12).                                                                                              |
| RUN-74  | `just docs`                        | Build docs site                        | `var/artifacts/docs/html/`                                                                                                                                                                                                                                                                                                                                                                                                                                     | Wraps RUN-16 (Sphinx).                                                                                                                                                                     |
| RUN-74A | `just doc-checks-fast`             | Fast doc checks on changed Markdown    | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Wraps `scripts.run.run_doc_checks_fast` with git diff defaults.                                                                                                                            |
| RUN-74B | `just precommit-fast`              | Pre-commit on staged files             | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Runs pre-commit without `--all-files` (use RUN-96 before release).                                                                                                                         |
| RUN-75  | `just check`                       | justfile policy + lint + tests         | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Wraps RUN-01 + RUN-90..92 + RUN-10.                                                                                                                                                        |
| RUN-75A | `just ci`                          | Docker full CI gate                    | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Runs `run_ci_pipeline --mode full` inside `gate-ci`.                                                                                                                                       |
| RUN-75B | `just ci-strict`                   | Docker strict CI gate                  | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Runs strict CI in `gate-ci` with hosted template presence/sync checks.                                                                                                                     |
| RUN-76  | `just lint`                        | justfile lint + format + type check    | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Ruff format/check + mypy + ty (RUN-90, RUN-90A, RUN-91, RUN-92).                                                                                                                           |
| RUN-77  | `just format`                      | Auto-format via Ruff                   | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Use before lint.                                                                                                                                                                           |
| RUN-78  | `just format-check`                | Ruff format check                      | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to RUN-92.                                                                                                                                                                      |
| RUN-79  | `just type-check`                  | Mypy + ty type check                   | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to RUN-90 + RUN-90A.                                                                                                                                                            |
| RUN-79A | `just ty-check`                    | Ty-only supplemental type check        | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to RUN-90A.                                                                                                                                                                     |
| RUN-79B | `just ty-baseline-refresh`         | Refresh tracked ty baseline            | `rules/lint/baselines/ty-baseline.json`                                                                                                                                                                                                                                                                                                                                                                                                                        | Use only after intentional debt re-baselining; pair with spec/change note.                                                                                                                 |
| RUN-79C | `just ty-baseline-check`           | Validate ty baseline governance        | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to RUN-90B.                                                                                                                                                                     |
| RUN-79D | `just ty-baseline-report`          | Generate ty baseline analytics         | `var/reports/quality/ty-baseline-report.{json,md}`                                                                                                                                                                                                                                                                                                                                                                                                             | Generates fresh local planning report.                                                                                                                                                     |
| RUN-79E | `just ty-baseline-wave-plan`       | Generate ty debt wave plan             | `var/reports/quality/ty-baseline-wave-plan.{json,md}`                                                                                                                                                                                                                                                                                                                                                                                                          | Generates deterministic remediation waves from baseline diagnostics.                                                                                                                       |
| RUN-79F | `just ty-baseline-report-check`    | Verify ty baseline analytics freshness | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Check-only mode for existing report artifacts.                                                                                                                                             |
| RUN-79G | `just ty-baseline-wave-plan-check` | Verify ty debt wave-plan freshness     | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Check-only mode for existing wave-plan artifacts.                                                                                                                                          |
| RUN-81  | `just ide-check`                   | IDE settings sync check                | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Equivalent to SSOT-29.                                                                                                                                                                     |
| RUN-82  | `just ide-sync`                    | Sync IDE settings                      | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Updates the tracked template.                                                                                                                                                              |
| RUN-83  | `just ide-apply`                   | Apply IDE template locally             | stdout                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Preferred cross-platform: `python -m scripts.run.run_ide_apply` (wraps `sync_ide_settings.py`; supports `--ruff-mode`, `--ruff-path`, `--mypy-path`, `--run-on-save`, `--no-run-on-save`). |

---

## Packaging + CI

| ID      | Command                                                                            | Purpose                          | Outputs                 | Notes                                                                                                                                                                  |
| ------- | ---------------------------------------------------------------------------------- | -------------------------------- | ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RUN-93  | `python -m pre_commit install`                                                     | Install pre-commit hooks         | `.git/hooks/`           | Requires ENV-19.                                                                                                                                                       |
| RUN-96  | `python -m pre_commit run --all-files`                                             | Run pre-commit hooks             | stdout                  | Matches CI pre-commit job (includes gitleaks, schema checks, nbstripout).                                                                                              |
| RUN-96A | `python -m pre_commit run gitleaks --all-files --hook-stage manual --color always` | Secrets scan                     | stdout                  | Mirrors CI `gitleaks` job (GitHub Actions + GitLab); CI uploads `var/reports/gitleaks/` (log + JSON).                                                                  |
| RUN-98  | `tox`                                                                              | Run tox matrix and quality gates | `var/cache/tox/`        | Uses `tox.ini`; in single-Python runtime `skip_missing_interpreters = true` can skip unavailable envs. Use local emulator matrix lanes for hard py36-py313 guarantees. |
| RUN-98A | `just gitleaks`                                                                    | Docker secrets scan              | `var/reports/gitleaks/` | Runs gitleaks lane in `gate-security`; if `.bin/gitleaks` exists, also writes JSON report.                                                                             |
| RUN-98B | `python -m scripts.sync.sync_ci_templates --target github,gitlab --check`          | Template drift check             | stdout                  | Add `--require-present` when hosted CI files are tracked/enforced.                                                                                                     |

---

## Hosted CI Templates (Optional)

- Source templates live under `.config/ci/`.
- Generate GitHub workflow:
  `python -m scripts.sync.sync_ci_templates --target github --force`.
- Generate GitLab pipeline:
  `python -m scripts.sync.sync_ci_templates --target gitlab --force`.
- Check generated hosted CI files against templates:
  `python -m scripts.sync.sync_ci_templates --target github,gitlab --check`.
- Enforce generated hosted file presence while checking:
  `python -m scripts.sync.sync_ci_templates --target github,gitlab --check --require-present`.
- Keep Docker gate lanes as the baseline even when hosted CI is not enabled.
- Execution checklist: `docs/operations/ci-checklist.md`.

---

## CI Local Gate Commands

Hosted CI templates run validation gates in remote pipelines; use these local commands to reproduce
the same baseline without repeating compose path/project details in docs.

| CI Job                        | Preferred Local Command    | Advanced Gate Route                                                                                                                                                                                   | Notes                                             |
| ----------------------------- | -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| Fast gate                     | `just ci-fast`             | `just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_pipeline --mode fast"`                                                                                                              | Uses policy local mode + changed-tests fast lane. |
| Full gate                     | `just ci`                  | `just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_pipeline --mode full"`                                                                                                              | Baseline local CI gate.                           |
| Strict gate                   | `just ci-strict`           | `just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_pipeline --mode full --check-hosted-templates --hosted-templates-require-present"`                                                  | Hosted-template enforcement lane.                 |
| Collaboration check           | `just collab-health`       | `just docker-gate-exec gate-dev args="python -m scripts.maintenance.harden_collaboration --refresh-cli-metadata --fail-on-open"`                                                                      | Gate-dev collaboration health lane.               |
| Collaboration fix             | `just collab-autofix`      | `just docker-gate-exec gate-dev args="python -m scripts.maintenance.harden_collaboration --apply --refresh-cli-metadata"`                                                                             | Applies safe collaboration remediations.          |
| Tests (fast)                  | `just test-fast`           | `just docker-gate-exec gate-ci args="python -m scripts.run.run_tests --fast"`                                                                                                                         | Fast test lane inside `gate-ci`.                  |
| Policy gates                  | `just policy`              | `just docker-gate-exec gate-dev args="python -m scripts.run.run_policy"`                                                                                                                              | Preferred over hand-built gate commands.          |
| Lint + format + type checks   | `just lint`                | `just docker-gate-exec gate-dev args="just lint"`                                                                                                                                                     | Preferred over ad-hoc host command chains.        |
| Pre-commit all                | `just precommit-all`       | `just docker-gate-exec gate-dev args="python -m pre_commit run --all-files --hook-stage manual --color always"`                                                                                       | Matches CI pre-commit semantics.                  |
| Secrets scan                  | `just gitleaks`            | `just docker-gate-exec gate-security args="python -m scripts.run.run_gitleaks_local"`                                                                                                                 | Security lane in `gate-security`.                 |
| GitHub/GitLab local emulation | `just ci-emulators`        | `just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_emulators --mode both"`                                                                                                             | Unified local emulator entrypoint.                |
| Tox matrix emulation          | `just ci-emulators-matrix` | `just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_emulators --mode both --act-workflow .config/ci/act.local.matrix.yml --gitlab-pipeline-file .config/ci/gitlab-ci.local.matrix.yml"` | Recommended pre-release compatibility gate.       |

Break-glass host execution (`DI_EFFECT_ALLOW_HOST_GATES=1`) is emergency-only and should be
temporary.

---

## Mermaid Fast Gate (Agentic)

Fast gate command:

```bash
python -m scripts.run.run_agentic_mermaid_ci_gate \
  --run-workflow \
  --workflow-skip-likec4 \
  --compare-cache \
  --max-warnings 0
```

Full-scope periodic audit (scheduled/manual):

```bash
python -m scripts.run.run_agentic_mermaid_pipeline \
  --run-workflow \
  --workflow-skip-likec4 \
  --dry-run \
  --fail-on-pending \
  --max-warnings 0 \
  --compare-root . \
  --no-compare-cache docs examples README.md
```

- Fast gate scope defaults to changed markdown under `docs/`, `examples/`, and root `README.md`.

- Performance threshold resolution in CI + `--compare-cache` mode:
  `--max-workflow-seconds` CLI > `DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS` >
  adaptive history > default `6.0`.

- Workflow duration history file:
  `var/artifacts/docs/diagram-design/workflow_seconds_history.json`.

- Latest workflow duration sample source:
  `var/artifacts/docs/diagram-design/agentic_pipeline_report.json`.

- Adaptive threshold tuning knobs:

  - `DI_EFFECT_MERMAID_ADAPTIVE_MIN_SAMPLES` (default `5`)
  - `DI_EFFECT_MERMAID_ADAPTIVE_WINDOW` (default `40`)
  - `DI_EFFECT_MERMAID_ADAPTIVE_TRIM_RATIO` (default `0.1`)
  - `DI_EFFECT_MERMAID_ADAPTIVE_MIN_SECONDS` (default `6.0`)
  - `DI_EFFECT_MERMAID_ADAPTIVE_MAX_SECONDS` (default `30.0`)
  - `DI_EFFECT_MERMAID_HISTORY_LIMIT` (default `60`)

- `check_mermaid_render --compare-cache` uses scope-aware artifact lifecycle:
  stale artifacts in current scope are pruned, other-scope cache entries are retained.

- Fully autonomous discovery + apply command (changed markdown scope by default):

  ```bash
  python -m scripts.maintenance.auto_optimize_docs \
    --apply --checks --workflow-skip-likec4 --compare-cache
  ```

  The command auto-detects Mermaid and Markdown opportunities, applies safe normalizations, runs the
  agentic Mermaid pipeline when Mermaid blocks exist, then executes post-checks and writes
  `var/artifacts/docs/auto-optimize/report.json`.

---

## Runbook Governance Rollout Closure

- **Status**: Active
- **Last Updated**: 2026-03-06
- **Reference map**: [Runbook Registry](runbook-registry.md)
- **Back**: [Runbook Registry](runbook-registry.md)
- **Up**: [Runbook Index](#runbook-index)

---

## Purpose

Execute the repository governance program as an operational system with explicit stage gates,
evidence outputs, and hard closure rules.

This runbook is the implementation surface for the 12-week governance plan and defines how to
finish with zero unresolved governance residuals.

---

## Runtime Prerequisites

1. Docker engine is running for Docker-first gate steps (`just ci-fast`, `just ci-strict`).
1. `just` and Python tooling are available in the active environment.
1. Break-glass host execution requires explicit approval and recorded evidence.

---

## Zero-Residual Contract

1. A stage is open until every listed command succeeds and every exit criterion is satisfied.
1. Any failed gate reopens the active stage.
1. Break-glass host execution is emergency-only and must be recorded in evidence.
1. Release readiness is blocked when unresolved governance findings exist.

---

## Program Timeline

| Stage                | Window     | Objective                                 | Hard Exit Gate                                             |
| -------------------- | ---------- | ----------------------------------------- | ---------------------------------------------------------- |
| `baseline_integrity` | Weeks 1-2  | baseline integrity and reproducibility    | policy, registry, and compliance checks pass without drift |
| `boundary_hardening` | Weeks 3-5  | boundary hardening and parity enforcement | Docker-first boundary checks and strict CI lane pass       |
| `drift_automation`   | Weeks 6-8  | drift automation and trend visibility     | governance scorecard and weekly trend reports are stable   |
| `release_governance` | Weeks 9-12 | release governance contract               | release checklist passes with auditable evidence package   |

---

## Accelerated Closure Program (Current Execution Authority)

Use this section when rapid convergence is required. It supersedes passive timeline pacing and
defines an execution-first closure path with no open technical residuals.

### A. Control lane (must stay green every day)

| Step | Command                                                              | Target                                            |
| ---- | -------------------------------------------------------------------- | ------------------------------------------------- |
| A1   | `just ci-strict-fastlocal`                                           | deterministic fast convergence gate remains green |
| A2   | `python -m scripts.sync.sync_ci_templates --check --require-present` | hosted CI template parity is preserved            |
| A3   | `python -m scripts.docs.generate_ssot_views --check`                 | SSOT control-plane registry remains synchronized  |
| A4   | `just ty-baseline-check`                                             | ty baseline debt cannot silently regress          |

Rules:

1. If A1 fails, pause feature work and remediate before adding new governance scope.
1. If A2 fails, fix template source (`.config/ci/*.template`) before hosted outputs.
1. If A3 fails, regenerate and re-check in the same change set.

### B. Parallel remediation streams (run concurrently)

| Stream | Scope                              | Primary Command Surface                                                                                                   | Exit Gate                                                 |
| ------ | ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------- |
| S1     | type-system baseline debt          | `python -m scripts.run.run_mypy`, `python -m scripts.run.run_ty`, `just ty-baseline-report`, `just ty-baseline-wave-plan` | full strict lane can run without skip flags               |
| S2     | prose/doc strictness baseline debt | `python -m pre_commit run vale --all-files`, doc auto-block checks                                                        | prose/doc checks pass without baseline-only noise         |
| S3     | generated artifact freshness       | inventory/scorecard/weekly generators                                                                                     | generated docs and reports are stable under repeated runs |
| S4     | release lane parity                | `just ci-strict`                                                                                                          | full strict local release gate passes end-to-end          |

Execution policy:

1. Keep S1-S4 in separate PR streams to avoid mixed rollback risk.
1. Merge only when each stream has explicit before/after evidence.
1. Re-run A1 after each stream merge to verify no regressions.

### C. Hard closure for accelerated program

Run in order:

1. `just ci-strict-fastlocal`
1. `just ci-strict`
1. `just ty-baseline-check`
1. `just ty-baseline-report`
1. `just ty-baseline-wave-plan`
1. `python -m scripts.maintenance.generate_governance_scorecard`
1. `python -m scripts.maintenance.generate_governance_weekly_report`
1. `python -m scripts.run.run_compliance_report --check`
1. `python -m scripts.maintenance.summarize_assumptions --path var/evidence --fail-on-revisit`
1. `python -m scripts.checks.check_doc_registry`
1. `python -m scripts.docs.generate_ssot_views --check`

Accelerated program closure is valid only when:

1. Both strict lanes (`ci-strict-fastlocal`, `ci-strict`) pass without skip/break-glass fallback.
1. No generator-driven churn remains after a second immediate re-run.
1. No open assumption with `revisit=true` remains in evidence.

---

## Global Preflight

Run once at the beginning of each stage:

| Step  | Command                                              | Expected Result                          |
| ----- | ---------------------------------------------------- | ---------------------------------------- |
| PF-01 | `just ci-fast`                                       | fast local gate baseline passes          |
| PF-02 | `python -m scripts.checks.check_execution_boundary`  | boundary markers and contracts are valid |
| PF-03 | `python -m scripts.checks.check_doc_registry`        | SSOT registry is complete and consistent |
| PF-04 | `python -m scripts.docs.generate_ssot_views --check` | control-plane registry is in sync        |

---

## Stage `baseline_integrity` (Weeks 1-2)

| Step  | Command                                                                                     | Required Evidence                               |
| ----- | ------------------------------------------------------------------------------------------- | ----------------------------------------------- |
| BI-01 | `python -m scripts.run.run_policy --mode full --evidence-tag governance_baseline_integrity` | `var/evidence/governance_baseline_integrity/`   |
| BI-02 | `python -m scripts.run.run_compliance_report`                                               | `var/reports/compliance/format-compliance.json` |
| BI-03 | `python -m scripts.checks.check_doc_naming --root docs/ssot`                                | successful stdout log                           |
| BI-04 | `python -m scripts.checks.check_doc_registry`                                               | successful stdout log                           |
| BI-05 | `python -m scripts.docs.generate_ssot_views`                                                | updated `docs/_meta/registry.toml`              |
| BI-06 | `python -m scripts.docs.generate_ssot_views --check`                                        | no sync delta reported                          |

Exit criteria:

1. No unresolved policy or documentation drift findings.
1. Registry, naming, and compliance checks are green on default lanes.
1. Evidence directory and compliance report are present and reviewable.

---

## Stage `boundary_hardening` (Weeks 3-5)

| Step  | Command                                                                                     | Required Evidence                    |
| ----- | ------------------------------------------------------------------------------------------- | ------------------------------------ |
| BH-01 | `python -m scripts.checks.check_execution_boundary`                                         | successful stdout log                |
| BH-02 | `just ci-strict`                                                                            | strict CI local gate log             |
| BH-03 | `python -m scripts.sync.sync_ci_templates --target github,gitlab --check --require-present` | template parity check log            |
| BH-04 | `python -m scripts.maintenance.summarize_assumptions --path var/evidence --fail-on-revisit` | no `revisit=true` assumptions remain |

Exit criteria:

1. Boundary checks pass consistently without host-only bypass paths.
1. Strict CI lane passes with hosted template parity enabled.
1. No open assumption requiring revisit remains.

---

## Stage `drift_automation` (Weeks 6-8)

| Step  | Command                                                           | Required Evidence                                                 |
| ----- | ----------------------------------------------------------------- | ----------------------------------------------------------------- |
| DA-01 | `python -m scripts.maintenance.generate_governance_scorecard`     | `var/reports/governance/governance-scorecard.json` and `.md`      |
| DA-02 | `python -m scripts.maintenance.generate_governance_weekly_report` | `var/reports/governance/section-governance-weekly.json` and `.md` |
| DA-03 | `python -m scripts.maintenance.format_migration_audit --check`    | no blocking format migration drift                                |
| DA-04 | `python -m scripts.run.run_compliance_report --check`             | compliance report freshness confirmed                             |
| DA-05 | `python -m scripts.docs.generate_ssot_views --check`              | control-plane registry remains synchronized                       |

Exit criteria:

1. Scorecard and weekly governance trends are produced on schedule.
1. Drift alerts are actionable and tracked through closure.
1. Compliance and registry checks remain stable under repeated runs.

---

## Stage `release_governance` (Weeks 9-12)

| Step  | Command                                                                                     | Required Evidence                           |
| ----- | ------------------------------------------------------------------------------------------- | ------------------------------------------- |
| RG-01 | `just ci-strict`                                                                            | strict release candidate gate log           |
| RG-02 | `python -m scripts.maintenance.generate_governance_scorecard`                               | current governance scorecard artifacts      |
| RG-03 | `python -m scripts.maintenance.generate_governance_weekly_report`                           | current weekly trend artifacts              |
| RG-04 | `python -m scripts.maintenance.summarize_assumptions --path var/evidence --fail-on-revisit` | no unresolved assumptions                   |
| RG-05 | `python -m scripts.checks.check_doc_registry`                                               | registry closure confirmation               |
| RG-06 | `python -m scripts.docs.generate_ssot_views --check`                                        | final registry synchronization confirmation |

Exit criteria:

1. Release checklist items are all complete.
1. No blocking governance gap remains.
1. Evidence package is complete and auditable.

---

## Hard Closure Gate (No Residuals)

Run this sequence before declaring completion:

1. `just ci-strict`
1. `python -m scripts.maintenance.generate_governance_scorecard`
1. `python -m scripts.maintenance.generate_governance_weekly_report`
1. `python -m scripts.run.run_compliance_report --check`
1. `python -m scripts.maintenance.summarize_assumptions --path var/evidence --fail-on-revisit`
1. `python -m scripts.checks.check_doc_registry`
1. `python -m scripts.docs.generate_ssot_views --check`

Closure is valid only when:

1. Every command exits successfully.
1. No open drift, assumption revisit, or registry mismatch remains.
1. Required artifacts exist in canonical report/evidence paths.

---

## Required Handoff Package

At closure, retain these artifacts:

1. `var/reports/governance/governance-scorecard.json`
1. `var/reports/governance/governance-scorecard.md`
1. `var/reports/governance/section-governance-weekly.json`
1. `var/reports/governance/section-governance-weekly.md`
1. `var/reports/compliance/format-compliance.json`
1. `docs/operations/registry-guide.md`
1. `docs/_meta/registry.toml`

---

## Escalation and Re-open Rules

1. Any hard gate failure reopens the current stage immediately.
1. Fix policy source first, then runtime consumers, then orchestration surfaces.
1. Re-run the full hard closure gate after remediation.
