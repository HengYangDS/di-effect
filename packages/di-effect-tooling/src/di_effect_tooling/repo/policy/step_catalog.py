"""Static policy step catalog for run_policy.

Responsibility: define the comprehensive list of policy enforcement steps.
Usage: imported by run_policy to build the execution plan.
Boundary: policy definitions and command mappings only.
"""

import sys
from typing import List

import di_effect_tooling.repo.policy.constants as policy_constants
import di_effect_tooling.repo.policy.shared as policy_shared
import di_effect_tooling.repo.policy.step_catalog_docs as policy_step_catalog_docs
from di_effect_tooling.lint.gate_policy import POLICY_GATE_BANDIT_MODES
from di_effect_tooling.lint.gate_policy import POLICY_GATE_DEPTRY_MODES
from di_effect_tooling.lint.gate_policy import POLICY_GATE_IMPORT_LINTER_MODES
from di_effect_tooling.lint.gate_policy import POLICY_GATE_PIP_AUDIT_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_ADVISORY_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_COVERAGE_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_POLICY_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_AUDIT_MODES
from di_effect_tooling.repo.layout import CORE_PACKAGE
from di_effect_tooling.repo.packages import package_module_path


def _build_base_steps(context: dict) -> List[dict]:
    """Build the base policy step catalog from prepared local context.

    Args:
        context (dict): Policy build context.

    Returns:
        List[dict]: List of base policy steps.
    """
    appendix_command = context['appendix_command']
    package_metadata_policy_command = context['package_metadata_policy_command']
    py36_step = context['py36_step']
    root = context['root']
    include_cli_checks = context['include_cli_checks']
    cli_smoke_command = context['cli_smoke_command']
    cli_completions_command = context['cli_completions_command']
    compat_imports_command = context['compat_imports_command']
    package_import_contracts_command = context['package_import_contracts_command']
    module_dependency_contracts_command = context['module_dependency_contracts_command']
    script_private_access_command = context['script_private_access_command']
    resource_uris_command = context['resource_uris_command']
    docs_root_value = context['docs_root_value']
    doc_naming_targets = context['doc_naming_targets']
    doc_path_guidance_command = context['doc_path_guidance_command']
    ssot_scan_targets = context['ssot_scan_targets']
    adr_targets = context['adr_targets']
    markdown_targets_for_checks = context['markdown_targets_for_checks']
    mermaid_command = context['mermaid_command']
    bom_command = context['bom_command']
    doc_registry_sync_command = context['doc_registry_sync_command']
    audit_process_lifecycle_command = context['audit_process_lifecycle_command']
    audit_process_lifecycle_enabled = context['audit_process_lifecycle_enabled']
    guidelines_links_command = context['guidelines_links_command']
    guidelines_links_enabled = context['guidelines_links_enabled']
    work_tracking_control_plane_lock_command = context['work_tracking_control_plane_lock_command']
    work_tracking_provider_contract_command = context['work_tracking_provider_contract_command']
    work_tracking_reconcile_command = context['work_tracking_reconcile_command']
    work_tracking_stability_command = context['work_tracking_stability_command']
    work_tracking_master_switch_command = context['work_tracking_master_switch_command']
    work_tracking_ops_cycle_command = context['work_tracking_ops_cycle_command']
    non_semantic_naming_command = context['non_semantic_naming_command']
    semantic_identifier_review_command = context['semantic_identifier_review_command']
    doc_redirect_mapping_duplication_command = context['doc_redirect_mapping_duplication_command']
    work_tracking_reconcile_enabled = context['work_tracking_reconcile_enabled']
    work_tracking_stability_window_enabled = context['work_tracking_stability_window_enabled']
    work_tracking_master_switch_enabled = context['work_tracking_master_switch_enabled']
    work_tracking_ops_cycle_enabled = context['work_tracking_ops_cycle_enabled']
    non_semantic_naming_enabled = context['non_semantic_naming_enabled']
    active_scope_legacy_terms_enabled = context['active_scope_legacy_terms_enabled']
    format_selection_changed_command = context['format_selection_changed_command']
    format_selection_full_command = context['format_selection_full_command']
    module_layout_command = context['module_layout_command']
    module_layout_env = context['module_layout_env']
    package_init_boundaries_command = context['package_init_boundaries_command']
    visibility_command = context['visibility_command']
    no_shims_command = context['no_shims_command']
    section_governance_command = context['section_governance_command']
    tool_stack_drift_command = context['tool_stack_drift_command']
    deptry_command = context['deptry_command']
    json_rendering_command = context['json_rendering_command']
    script_literals_command = context['script_literals_command']
    cross_platform_compat_command = context['cross_platform_compat_command']
    hosted_ci_validation_enabled = context['hosted_ci_validation_enabled']
    steps = [
        policy_shared._make_step(
            'Validate policy registry',
            [sys.executable, 'scripts/checks/validate_policy_registry.py'],
            requires=['policy'],
        ),
        policy_shared._make_step(
            'Export policy registry JSON',
            [sys.executable, 'scripts/generate/export_policy_registry_json.py'],
            requires=['policy'],
        ),
        policy_shared._make_step(
            'Generate policy appendix',
            appendix_command,
            requires=['policy', 'docs_ssot'],
        ),
        policy_shared._make_step(
            'Check optional requirement groups',
            [sys.executable, 'scripts/generate/generate_optional_requirement_groups.py', '--check'],
            requires=['packages', 'pyproject', 'requirements'],
        ),
        policy_shared._make_step(
            'Check package metadata policy tables',
            package_metadata_policy_command,
            requires=['packages', 'docs_ssot'],
        ),
        policy_shared._make_step(
            'Check format selection guide allowlist',
            [sys.executable, 'scripts/sync/sync_format_selection_guide.py', '--check'],
            requires=['docs_ssot'],
        ),
        policy_shared._make_step(
            'Check MCP example overlay sync',
            [sys.executable, 'scripts/sync/sync_mcp_examples.py', '--check'],
            requires=['packages', 'cli'],
        ),
        policy_shared._make_step(
            'Check dev requirements',
            [sys.executable, 'scripts/generate/generate_dev_requirements.py', '--check'],
            requires=['packages', 'requirements'],
        ),
        policy_shared._make_step(
            'Check tooling lists',
            [sys.executable, 'scripts/sync/sync_tooling_lists.py', '--check'],
            requires=['packages', 'pyproject'],
        ),
        policy_shared._make_step(
            'Check optional dependency usage',
            [sys.executable, 'scripts/checks/check_optional_dependencies.py'],
            requires=['packages'],
        ),
        policy_shared._make_step(
            'Check optional extras',
            [sys.executable, 'scripts/checks/check_optional_extras.py'],
            requires=['packages'],
        ),
        policy_shared._make_step(
            'Check pyproject layout',
            [sys.executable, 'scripts/checks/check_pyproject_layout.py'],
            requires=['packages', 'pyproject'],
        ),
        policy_shared._make_step(
            'Check dependency consistency',
            [sys.executable, 'scripts/checks/check_dependency_consistency.py'],
            requires=['packages', 'pyproject'],
        ),
        policy_shared._make_step(
            'Check dependency floors',
            [sys.executable, 'scripts/checks/check_dependency_floor.py'],
            requires=['requirements'],
        ),
        policy_shared._make_step(
            'Check lock platform markers',
            [sys.executable, 'scripts/checks/check_lock_platform_markers.py'],
            requires=['requirements'],
        ),
        policy_shared._make_step(
            'Check package metadata',
            [sys.executable, 'scripts/checks/check_package_metadata.py'],
            requires=['packages', 'pyproject'],
        ),
        policy_shared._make_step(
            'Check package build targets',
            [sys.executable, 'scripts/checks/check_package_build_targets.py'],
            requires=['packages', 'pyproject'],
        ),
        policy_shared._make_step(
            'Check package deployment contract',
            [sys.executable, 'scripts/checks/check_package_deployment_contract.py'],
            requires=['packages', 'pyproject', 'docs_ssot'],
        ),
        policy_shared._make_step(
            'Check package metadata helper usage',
            [sys.executable, 'scripts/checks/check_package_metadata_helper_usage.py'],
            requires=['packages', 'scripts'],
        ),
        policy_shared._make_step(
            'Check docs TOML helper usage',
            [sys.executable, 'scripts/checks/check_docs_toml_helper_usage.py'],
            requires=['packages', 'scripts'],
        ),
        policy_shared._make_step(
            'Check mapping helper usage',
            [sys.executable, 'scripts/checks/check_mapping_helper_usage.py'],
            requires=['packages', 'scripts', 'tests', 'tools'],
        ),
        *([py36_step] if py36_step else []),
        policy_shared._make_step(
            'Check CLI framework',
            [sys.executable, 'scripts/checks/check_cli_framework.py'],
            requires=['cli_apps'],
        ),
        policy_shared._make_step(
            'Check CLI config wiring',
            [sys.executable, 'scripts/checks/check_cli_config.py'],
            requires=['cli_apps'],
        ),
        *(
            [
                policy_shared._make_step(
                    'Check CLI smoke',
                    cli_smoke_command,
                    requires=['cli_smoke'],
                )
            ]
            if include_cli_checks
            else []
        ),
        policy_shared._make_step(
            'Check CLI inventory',
            [sys.executable, 'scripts/sync/sync_cli_inventory.py', '--check'],
            requires=['cli_inventory', 'docs_ssot'],
        ),
        policy_shared._make_step(
            'Check quality tooling inventory',
            [sys.executable, 'scripts/generate/generate_quality_tool_inventory.py', '--check'],
            requires=['quality_inventory'],
            modes=list(QUALITY_INVENTORY_POLICY_MODES),
        ),
        policy_shared._make_step(
            'Check quality tooling inventory coverage',
            [sys.executable, 'scripts/checks/check_quality_tooling_inventory.py'],
            requires=['quality_inventory'],
            modes=list(QUALITY_INVENTORY_COVERAGE_MODES),
        ),
        policy_shared._make_step(
            'Check governance principle registry',
            [sys.executable, 'scripts/checks/check_principle_registry.py'],
            requires=['config'],
        ),
        policy_shared._make_step(
            'Check governance principle coverage',
            [sys.executable, 'scripts/checks/check_principle_coverage.py'],
            requires=['config'],
        ),
        policy_shared._make_step(
            'Audit strict quality profiles',
            [sys.executable, 'scripts/run/run_quality_strict_audits.py'],
            requires=['lint_config', 'text'],
            modes=list(QUALITY_STRICT_AUDIT_MODES),
        ),
        policy_shared._make_step(
            'Audit advisory quality checks',
            [sys.executable, 'scripts/run/run_quality_advisory_audits.py'],
            requires=['text'],
            modes=list(QUALITY_ADVISORY_MODES),
        ),
        policy_shared._make_step(
            'Check IDE settings',
            [
                sys.executable,
                'scripts/sync/sync_ide_settings.py',
                '--check',
                '--ide-dir',
                '.config/ide/pycharm',
            ],
            requires=[],
        ),
        policy_shared._make_step(
            'Check CLI plugins',
            [sys.executable, '-m', 'di_effect_cli.doctor', 'doctor', 'plugins', '--check'],
            requires=['cli_apps'],
        ),
        policy_shared._make_step(
            'Check plugin manifest schema',
            [sys.executable, 'scripts/checks/check_plugin_manifest_schema.py'],
            requires=['core'],
        ),
        *(
            [
                policy_shared._make_step(
                    'Check CLI completions',
                    cli_completions_command,
                    requires=['cli_completions'],
                )
            ]
            if include_cli_checks
            else []
        ),
        policy_shared._make_step(
            'Check TypeVar imports',
            [
                sys.executable,
                'scripts/checks/check_typevar_imports.py',
                str(package_module_path(CORE_PACKAGE, root)),
            ],
            requires=['core'],
        ),
        policy_shared._make_step(
            'Check compat imports',
            compat_imports_command,
            requires=['packages'],
        ),
        policy_shared._make_step(
            'Check compatibility-marker keywords',
            no_shims_command,
            requires=['text'],
        ),
        policy_shared._make_step(
            'Check require_callable usage',
            [sys.executable, 'scripts/checks/check_require_callable.py'],
            requires=['packages'],
        ),
        policy_shared._make_step(
            'Check compat public exports',
            [sys.executable, 'scripts/checks/check_compat_public_api.py'],
            requires=['packages'],
        ),
        policy_shared._make_step(
            'Check compat capability authority',
            [sys.executable, 'scripts/checks/check_compat_capability_authority.py'],
            requires=['packages', 'scripts', 'tools', 'examples'],
        ),
        policy_shared._make_step(
            'Check assembly dependency contracts',
            [sys.executable, 'scripts/checks/check_assembly_dependency_contracts.py'],
            requires=['packages'],
        ),
        *(
            [
                policy_shared._make_step(
                    'Check package import contracts',
                    package_import_contracts_command,
                    requires=['packages', 'config'],
                )
            ]
            if package_import_contracts_command
            else []
        ),
        policy_shared._make_step(
            'Check module dependency contracts',
            module_dependency_contracts_command,
            requires=['packages', 'config'],
        ),
        policy_shared._make_step(
            'Check import boundary contracts',
            [sys.executable, 'scripts/checks/check_import_boundary_contracts.py'],
            requires=['packages', 'tests', 'examples', 'scripts', 'tools', 'config'],
        ),
        policy_shared._make_step(
            'Check import linter',
            [sys.executable, '-m', 'scripts.run.run_import_linter'],
            requires=['packages'],
            modes=list(POLICY_GATE_IMPORT_LINTER_MODES),
        ),
        policy_shared._make_step(
            'Check deptry dependency hygiene',
            deptry_command,
            requires=['packages', 'pyproject', 'config'],
            modes=list(POLICY_GATE_DEPTRY_MODES),
        ),
        policy_shared._make_step(
            'Check BOM markers and line endings',
            bom_command,
            requires=['text'],
        ),
        policy_shared._make_step(
            'Check Repo ontology compiled view',
            [sys.executable, 'scripts/generate/generate_repo_ontology_view.py', '--check'],
            requires=['docs', 'scripts', 'config', 'packages'],
        ),
        policy_shared._make_step(
            'Check doc registry sync',
            doc_registry_sync_command,
            requires=['docs', 'scripts'],
        ),
        policy_shared._make_step(
            'Check DocOS artifacts',
            [sys.executable, '-m', 'scripts.docs.generate_docos_artifacts', '--check'],
            requires=['docs', 'scripts', 'config', 'packages'],
        ),
        policy_shared._make_step(
            'Check doc naming',
            [
                sys.executable,
                'scripts/checks/check_doc_naming.py',
                '--root',
                docs_root_value,
                *doc_naming_targets,
            ],
            requires=['docs_md', 'doc_naming_policy'],
        ),
        policy_shared._make_step(
            'Check doc filename casing',
            [
                sys.executable,
                'scripts/checks/check_doc_filename_casing.py',
                *markdown_targets_for_checks,
            ],
            requires=['markdown', 'doc_naming_policy'],
        ),
        policy_shared._make_step(
            'Check doc path guidance',
            doc_path_guidance_command,
            requires=['markdown'],
        ),
        policy_shared._make_step(
            'Check doc placeholders',
            [
                sys.executable,
                'scripts/maintenance/scan_placeholders.py',
                '--root',
                docs_root_value,
                *ssot_scan_targets,
            ],
            requires=['docs_ssot_md'],
        ),
        policy_shared._make_step(
            'Heal MCP memory root pollution',
            [sys.executable, 'scripts/maintenance/heal_mcp_memory_root_pollution.py'],
        ),
        policy_shared._make_step(
            'Check root artifacts', [sys.executable, 'scripts/checks/check_root_artifacts.py']
        ),
        policy_shared._make_step(
            'Check repo root layout',
            [sys.executable, 'scripts/checks/check_repo_root_layout.py'],
        ),
        policy_shared._make_step(
            'Check OpenSpec artifact path contract',
            [sys.executable, 'scripts/checks/check_openspec_artifact_paths.py'],
            requires=['markdown', 'ci_templates'],
        ),
        policy_shared._make_step(
            'Check agent backend contract',
            [sys.executable, 'scripts/checks/check_agent_backend_contract.py'],
            requires=['markdown'],
        ),
        policy_shared._make_step(
            'Check agent guide contract',
            [sys.executable, 'scripts/checks/check_agent_guide_contract.py'],
            requires=['markdown', 'config'],
        ),
        policy_shared._make_step(
            'Check AI signature residue',
            [sys.executable, 'scripts/checks/check_no_ai_signature_residue.py'],
            requires=['text'],
        ),
        policy_shared._make_step(
            'Check MCP render contract',
            [sys.executable, 'scripts/checks/check_mcp_render_contract.py'],
            requires=['mcp', 'config'],
        ),
        policy_shared._make_step(
            'Check MCP/service invocation evidence',
            [sys.executable, 'scripts/checks/check_mcp_service_invocations.py'],
        ),
        policy_shared._make_step(
            'Check policy SSOT guard',
            [sys.executable, 'scripts/checks/check_policy_ssot_guard.py'],
            requires=['packages', 'config'],
        ),
        policy_shared._make_step(
            'Check opportunity discovery scope',
            [sys.executable, 'scripts/checks/check_opportunity_discovery_scope.py'],
            requires=['packages', 'scripts', 'tests', 'examples', 'tools'],
        ),
        policy_shared._make_step(
            'Check config layout', [sys.executable, 'scripts/checks/check_config_layout.py']
        ),
        policy_shared._make_step(
            'Check action profile contracts',
            [sys.executable, 'scripts/checks/check_action_profile_contracts.py'],
            requires=['scripts', 'config'],
        ),
        policy_shared._make_step(
            'Check tool-stack drift', tool_stack_drift_command, requires=['text']
        ),
        policy_shared._make_step('Check section governance', section_governance_command),
        policy_shared._make_step(
            'Check governance mapping',
            [sys.executable, 'scripts/generate/generate_governance_mapping.py', '--check'],
            requires=['governance_reporting'],
        ),
        policy_shared._make_step(
            'Generate governance reflection report',
            [sys.executable, 'scripts/maintenance/generate_governance_reflection_report.py'],
            requires=['governance_reporting'],
            modes=[policy_constants.POLICY_MODE_FULL, policy_constants.POLICY_MODE_SCHEDULED],
        ),
        policy_shared._make_step(
            'Run Meta-Thinking cycle',
            [sys.executable, '-m', 'scripts.maintenance.run_meta_thinking_cycle'],
            modes=[
                policy_constants.POLICY_MODE_FAST,
                policy_constants.POLICY_MODE_LOCAL,
                policy_constants.POLICY_MODE_FULL,
            ],
        ),
        policy_shared._make_step(
            'Generate governance scorecard',
            [sys.executable, 'scripts/maintenance/generate_governance_scorecard.py'],
            requires=['governance_reporting'],
            modes=[policy_constants.POLICY_MODE_FULL, policy_constants.POLICY_MODE_SCHEDULED],
        ),
        policy_shared._make_step(
            'Check CI template consistency',
            [sys.executable, 'scripts/checks/check_ci_template_consistency.py'],
            requires=['ci_templates'],
        ),
        policy_shared._make_step(
            'Check branch promotion policy',
            [sys.executable, 'scripts/checks/check_branch_promotion_policy.py'],
        ),
        policy_shared._make_step(
            'Check GitLab branch governance contract',
            [sys.executable, 'scripts/checks/check_gitlab_branch_governance_contract.py'],
        ),
        *(
            [
                policy_shared._make_step(
                    'Check hosted CI definitions',
                    [
                        sys.executable,
                        '-m',
                        'scripts.maintenance.hosted_ci_validation',
                        '--gitlab-dry-run',
                        '--gitlab-include-jobs',
                    ],
                    requires=['hosted_ci'],
                )
            ]
            if hosted_ci_validation_enabled
            else []
        ),
        policy_shared._make_step(
            'Check format selection (changed, blocking)',
            format_selection_changed_command,
            requires=['text'],
            modes=[policy_constants.POLICY_MODE_FAST, policy_constants.POLICY_MODE_LOCAL],
        ),
        policy_shared._make_step(
            'Check format selection (full, blocking)',
            format_selection_full_command,
            requires=['text'],
            modes=[policy_constants.POLICY_MODE_FULL, policy_constants.POLICY_MODE_SCHEDULED],
        ),
        policy_shared._make_step(
            'Check format template schema',
            [sys.executable, 'scripts/checks/check_format_template_schema.py'],
            requires=['text'],
        ),
        policy_shared._make_step(
            'Check var layout', [sys.executable, 'scripts/checks/check_var_layout.py']
        ),
        policy_shared._make_step(
            'Check tools state',
            [sys.executable, 'scripts/checks/check_tools_state.py'],
            requires=['tools', 'config'],
        ),
        policy_shared._make_step(
            'Check test layout',
            [sys.executable, 'scripts/checks/check_test_layout.py'],
            requires=['tests'],
        ),
        policy_shared._make_step(
            'Check module layout',
            module_layout_command,
            requires=['python'],
            env=module_layout_env,
        ),
        policy_shared._make_step(
            'Check package init boundaries',
            package_init_boundaries_command,
            requires=['packages'],
        ),
        policy_shared._make_step(
            'Check package data layout',
            [sys.executable, 'scripts/checks/check_package_data_layout.py'],
            requires=['packages'],
        ),
        policy_shared._make_step(
            'Check private import boundaries',
            visibility_command,
            requires=['packages'],
        ),
        policy_shared._make_step(
            'Check non-canonical artifact paths',
            [sys.executable, 'scripts/checks/check_noncanonical_artifact_paths.py'],
            requires=['markdown'],
        ),
        policy_shared._make_step(
            'Check JSON rendering',
            json_rendering_command,
            requires=['python'],
        ),
        policy_shared._make_step(
            'Check script literals',
            script_literals_command,
            requires=['text'],
        ),
        policy_shared._make_step(
            'Check path-resolution wrappers',
            [sys.executable, 'scripts/checks/check_path_resolution_wrappers.py'],
            requires=['scripts'],
        ),
        policy_shared._make_step(
            'Check artifact path defaults',
            [sys.executable, 'scripts/checks/check_artifact_path_defaults.py'],
            requires=['scripts'],
        ),
        policy_shared._make_step(
            'Check script private-access',
            script_private_access_command,
            requires=['scripts'],
        ),
        policy_shared._make_step(
            'Check public/private alias shims',
            [sys.executable, 'scripts/checks/check_public_private_alias_shims.py'],
            requires=['python'],
        ),
        policy_shared._make_step(
            'Check tracked backup/residual artifacts',
            [sys.executable, 'scripts/checks/check_no_backup_artifacts.py'],
            requires=['text'],
        ),
        policy_shared._make_step(
            'Check Bandit security',
            [sys.executable, '-m', 'scripts.run.run_bandit'],
            requires=['packages'],
            modes=list(POLICY_GATE_BANDIT_MODES),
        ),
        policy_shared._make_step(
            'Check pip-audit security',
            [sys.executable, '-m', 'scripts.run.run_pip_audit'],
            requires=['requirements', 'pyproject'],
            modes=list(POLICY_GATE_PIP_AUDIT_MODES),
        ),
        policy_shared._make_step(
            'Check Temporal runtime governance',
            [sys.executable, 'scripts/checks/check_temporal_runtime_governance.py'],
            requires=['text'],
        ),
        policy_shared._make_step(
            'Check Temporal domain boundaries',
            [sys.executable, 'scripts/checks/check_temporal_domain_boundaries.py'],
            requires=['text'],
        ),
        *(
            [
                policy_shared._make_step(
                    'Audit process lifecycle governance',
                    audit_process_lifecycle_command,
                    requires=['text'],
                )
            ]
            if audit_process_lifecycle_enabled
            else []
        ),
        policy_shared._make_step(
            'Check spec deltas',
            [sys.executable, 'scripts/checks/check_spec_deltas.py'],
        ),
        policy_shared._make_step(
            'Check OpenSpec taxonomy overview',
            [sys.executable, 'scripts/checks/check_openspec_taxonomy_overview.py'],
            requires=['openspec_taxonomy'],
        ),
        policy_shared._make_step(
            'Generate OpenSpec routing signals',
            [sys.executable, '-m', 'scripts.maintenance.generate_openspec_routing_signals'],
        ),
        policy_shared._make_step(
            'Check OpenSpec change completeness',
            [sys.executable, 'scripts/checks/check_openspec_change_completeness.py'],
        ),
        policy_shared._make_step(
            'Check OpenSpec archive layout',
            [
                sys.executable,
                '-m',
                'scripts.maintenance.normalize_openspec_archive_layout',
                '--check',
            ],
        ),
        policy_shared._make_step(
            'Check work-tracking control-plane lock',
            work_tracking_control_plane_lock_command,
        ),
        policy_shared._make_step(
            'Check work-tracking provider contract',
            work_tracking_provider_contract_command,
        ),
        policy_shared._make_step(
            'Check primary worktree branch',
            [sys.executable, 'scripts/checks/check_primary_worktree_branch.py'],
        ),
        *(
            [
                policy_shared._make_step(
                    'Reconcile work-tracking dual-track state',
                    work_tracking_reconcile_command,
                )
            ]
            if work_tracking_reconcile_enabled
            else []
        ),
        *(
            [
                policy_shared._make_step(
                    'Check work-tracking stability window',
                    work_tracking_stability_command,
                )
            ]
            if work_tracking_stability_window_enabled
            else []
        ),
        *(
            [
                policy_shared._make_step(
                    'Run work-tracking master-switch drill',
                    work_tracking_master_switch_command,
                )
            ]
            if work_tracking_master_switch_enabled
            else []
        ),
        *(
            [
                policy_shared._make_step(
                    'Run work-tracking master-switch snapshot',
                    context['work_tracking_master_switch_snapshot_command'],
                )
            ]
            if context['work_tracking_master_switch_snapshot_enabled']
            else []
        ),
        *(
            [
                policy_shared._make_step(
                    'Run work-tracking ops cycle',
                    work_tracking_ops_cycle_command,
                )
            ]
            if work_tracking_ops_cycle_enabled
            else []
        ),
        *(
            [
                policy_shared._make_step(
                    'Check non-semantic naming',
                    non_semantic_naming_command,
                    requires=['text'],
                ),
                policy_shared._make_step(
                    'Check semantic identifier review',
                    semantic_identifier_review_command,
                    requires=['text'],
                ),
                policy_shared._make_step(
                    'Check doc redirect mapping duplication',
                    doc_redirect_mapping_duplication_command,
                    requires=['text'],
                ),
            ]
            if non_semantic_naming_enabled
            else []
        ),
        *(
            [
                policy_shared._make_step(
                    'Check active-scope legacy terms',
                    [sys.executable, '-m', 'scripts.checks.check_active_legacy_terms'],
                )
            ]
            if active_scope_legacy_terms_enabled
            else []
        ),
        *(
            [
                policy_shared._make_step(
                    'Run planning/02 archive queue dry-run',
                    context['planning_archive_candidate_queue_dry_run_command'],
                )
            ]
            if context['planning_archive_candidate_queue_dry_run_enabled']
            else []
        ),
        policy_shared._make_step(
            'Check agentic workflow summary contract',
            [sys.executable, 'scripts/checks/check_agentic_workflow_summary_contract.py'],
        ),
        policy_shared._make_step(
            'Generate handoff recovery contract',
            [sys.executable, '-m', 'scripts.maintenance.generate_handoff_recovery_contract'],
            requires=['handoff', 'scripts'],
        ),
        policy_shared._make_step(
            'Check handoff recovery contract',
            [sys.executable, 'scripts/checks/check_handoff_recovery_contract.py'],
            requires=['handoff', 'scripts'],
        ),
        policy_shared._make_step(
            'Check cross-platform compatibility',
            cross_platform_compat_command,
            requires=['text'],
        ),
        *(
            [
                policy_shared._make_step(
                    'Check guidelines links',
                    guidelines_links_command,
                    requires=['markdown'],
                )
            ]
            if guidelines_links_enabled
            else []
        ),
        policy_shared._make_step(
            'Check resource registry',
            [sys.executable, 'scripts/generate/generate_resource_registry.py', '--check'],
            requires=['resources'],
        ),
        policy_shared._make_step(
            'Check resource schema',
            [sys.executable, 'scripts/checks/check_resource_schema.py'],
            requires=['resources'],
        ),
        policy_shared._make_step(
            'Check resource URIs',
            resource_uris_command,
            requires=['resources', 'text'],
        ),
        policy_shared._make_step(
            'Check resource script locations',
            [sys.executable, 'scripts/checks/check_resource_script_locations.py'],
            requires=['resources', 'text'],
        ),
    ]
    steps.extend(
        policy_step_catalog_docs._docs_and_reporting_steps(
            docs_root_value=docs_root_value,
            ssot_scan_targets=ssot_scan_targets,
            adr_targets=adr_targets,
            markdown_targets_for_checks=markdown_targets_for_checks,
            mermaid_command=mermaid_command,
        )
    )
    return steps
