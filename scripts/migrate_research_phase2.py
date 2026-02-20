#!/usr/bin/env python3
"""Migrate remaining research files from sections/ to new categories.

Phase 2: Complete the migration of remaining 117 files.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

# ============================================================================
# Config
# ============================================================================

RESEARCH_DIR = Path('docs/research')
DOLPHINDB_SECTIONS = RESEARCH_DIR / 'vendors/dolphindb/sections'
GOVERNANCE_SECTIONS = RESEARCH_DIR / 'platform/governance/sections'
DOLPHINDB_BASE = RESEARCH_DIR / 'vendors/dolphindb'
GOVERNANCE_BASE = RESEARCH_DIR / 'platform/governance'

# DolphinDB: 80 files -> 10 categories
DOLPHINDB_PHASE2_MAPPING = {
    # 05_technical/ - 04-06 series (17 files)
    '04_capacity_baselines.md': '05_technical/capacity_baselines.md',
    '04_consistency_quality.md': '05_technical/consistency_quality.md',
    '04_lifecycle_tiers.md': '05_technical/lifecycle_tiers.md',
    '04_reliability_recovery.md': '05_technical/reliability_recovery.md',
    '04_security_access.md': '05_technical/security_access.md',
    '05_execution_checklist.md': '05_technical/execution_checklist.md',
    '05_observability_alerting.md': '05_technical/observability_alerting.md',
    '05_reference_blueprint.md': '05_technical/reference_blueprint.md',
    '05_risk_and_migration.md': '05_technical/risk_migration.md',
    '05_validation_matrix.md': '05_technical/validation_matrix.md',
    '06_acceptance_optimizations.md': '05_technical/acceptance_optimizations.md',
    '06_baseline_load_test.md': '05_technical/baseline_load_test.md',
    '06_canary_rollback.md': '05_technical/canary_rollback.md',
    '06_org_raci.md': '05_technical/org_raci.md',
    '06_risks_and_capacity.md': '05_technical/risks_capacity.md',
    '06_schema_script_standards.md': '05_technical/schema_script_standards.md',
    '06_tactical_plan.md': '05_technical/tactical_plan.md',
    # 06_templates/ - 08 series (10 files)
    '08_ddl_cash_corp_actions.md': '06_templates/ddl_cash_corp_actions.md',
    '08_ddl_risk_nav.md': '06_templates/ddl_risk_nav.md',
    '08_ddl_signals.md': '06_templates/ddl_signals.md',
    '08_load_test_skeleton.md': '06_templates/load_test_skeleton.md',
    '08_pipeline_skeleton.md': '06_templates/pipeline_skeleton.md',
    '08_query_templates.md': '06_templates/query_templates.md',
    '08_stream_engine_examples.md': '06_templates/stream_engine_examples.md',
    '08_streaming_sql_cep.md': '06_templates/streaming_sql_cep.md',
    '08_templates_streaming_ddl_core.md': '06_templates/streaming_ddl_core.md',
    '08_templates_streaming_quality.md': '06_templates/streaming_quality.md',
    # 07_optimization/ - 09 series (6 files)
    '09_patch_backfill.md': '07_optimization/patch_backfill.md',
    '09_performance_tuning.md': '07_optimization/performance_tuning.md',
    '09_pit_cdc.md': '07_optimization/pit_cdc.md',
    '09_query_optimization.md': '07_optimization/query_optimization.md',
    '09_subscription_fault_tolerance.md': '07_optimization/subscription_fault_tolerance.md',
    # 08_operations/ - 10 series (8 files)
    '10_ops_delivery_flow.md': '08_operations/delivery_flow.md',
    '10_ops_ingest_standardization.md': '08_operations/ingest_standardization.md',
    '10_ops_metadata_isolation.md': '08_operations/metadata_isolation.md',
    '10_ops_productization_service.md': '08_operations/productization_service.md',
    '10_ops_release_management.md': '08_operations/release_management.md',
    '10_ops_runbook.md': '08_operations/runbook.md',
    '10_ops_schema_evolution.md': '08_operations/schema_evolution.md',
    '10_ops_sli_slo.md': '08_operations/sli_slo.md',
    # 09_services/ - 11 series (7 files)
    '11_audit_isolation.md': '09_services/audit_isolation.md',
    '11_contracts_and_versioning.md': '09_services/contracts_versioning.md',
    '11_people_and_improvement.md': '09_services/people_improvement.md',
    '11_quality_dictionary.md': '09_services/quality_dictionary.md',
    '11_service_interfaces.md': '09_services/service_interfaces.md',
    '11_serving_views.md': '09_services/serving_views.md',
    '11_testing_and_gates.md': '09_services/testing_gates.md',
    # 10_monitoring/ - 12 series (10 files)
    '12_capacity_estimation.md': '10_monitoring/capacity_estimation.md',
    '12_domain_dictionary.md': '10_monitoring/domain_dictionary.md',
    '12_interface_contracts.md': '10_monitoring/interface_contracts.md',
    '12_monitoring_dashboard.md': '10_monitoring/dashboard.md',
    '12_multi_cluster_collab.md': '10_monitoring/multi_cluster_collab.md',
    '12_ops_scripts.md': '10_monitoring/ops_scripts.md',
    '12_partition_tuning.md': '10_monitoring/partition_tuning.md',
    '12_regression_scenarios.md': '10_monitoring/regression_scenarios.md',
    '12_release_mechanism.md': '10_monitoring/release_mechanism.md',
    '12_resource_governance.md': '10_monitoring/resource_governance.md',
    # 11_integration/ - 13 series (5 files)
    '13_alignment_di_effect.md': '11_integration/alignment_di_effect.md',
    '13_catalog_security.md': '11_integration/catalog_security.md',
    '13_end_to_end_path.md': '11_integration/end_to_end_path.md',
    '13_ops_checklists.md': '11_integration/ops_checklists.md',
    '13_promotion_checklist.md': '11_integration/promotion_checklist.md',
    # 12_scale/ - 14 series (7 files)
    '14_cost_and_ops_governance.md': '12_scale/cost_ops_governance.md',
    '14_environment_release.md': '12_scale/environment_release.md',
    '14_index_and_late_data.md': '12_scale/index_late_data.md',
    '14_multi_asset_models.md': '12_scale/multi_asset_models.md',
    '14_multi_market_and_dr.md': '12_scale/multi_market_dr.md',
    '14_scale_assumptions.md': '12_scale/assumptions.md',
    '14_sla_budget_and_gates.md': '12_scale/sla_budget_gates.md',
    # 13_export/ - 15 series (5 files)
    '15_downstream_consumption.md': '13_export/downstream_consumption.md',
    '15_export_exchange_formats.md': '13_export/exchange_formats.md',
    '15_governance_templates_note.md': '13_export/governance_templates_note.md',
    '15_scale_out_strategy.md': '13_export/scale_out_strategy.md',
    '15_training_data.md': '13_export/training_data.md',
    # 14_diagnostics/ - 16 series (6 files)
    '16_diagnostics_and_capacity.md': '14_diagnostics/capacity.md',
    '16_import_throughput.md': '14_diagnostics/import_throughput.md',
    '16_multi_model_mapping.md': '14_diagnostics/multi_model_mapping.md',
    '16_perf_and_profiling.md': '14_diagnostics/perf_profiling.md',
    '16_script_versioning.md': '14_diagnostics/script_versioning.md',
    '16_streaming_cep.md': '14_diagnostics/streaming_cep.md',
}

# Governance: 37 files -> 5 categories
GOVERNANCE_PHASE2_MAPPING = {
    # 09_observability/ - 08-09 series (9 files)
    '08_feature_model_monitoring.md': '09_observability/feature_model_monitoring.md',
    '08_tenant_onboarding.md': '09_observability/tenant_onboarding.md',
    '09_anomaly_self_healing.md': '09_observability/anomaly_self_healing.md',
    '09_caching_nearline.md': '09_observability/caching_nearline.md',
    '09_chaos_drills.md': '09_observability/chaos_drills.md',
    '09_data_map_sync.md': '09_observability/data_map_sync.md',
    '09_schema_registry.md': '09_observability/schema_registry.md',
    '09_security_baseline.md': '09_observability/security_baseline.md',
    '09_sla_metrics.md': '09_observability/sla_metrics.md',
    # 10_advanced/ - 10 series (11 files)
    '10_change_freeze.md': '10_advanced/change_freeze.md',
    '10_contract_tests.md': '10_advanced/contract_tests.md',
    '10_cross_region_strategy.md': '10_advanced/cross_region_strategy.md',
    '10_dependency_drills.md': '10_advanced/dependency_drills.md',
    '10_incident_response.md': '10_advanced/incident_response.md',
    '10_key_lifecycle.md': '10_advanced/key_lifecycle.md',
    '10_platform_value.md': '10_advanced/platform_value.md',
    '10_portal_self_service.md': '10_advanced/portal_self_service.md',
    '10_retention_legal_hold.md': '10_advanced/retention_legal_hold.md',
    '10_retirement.md': '10_advanced/retirement.md',
    '10_retirement_notice_windows.md': '10_advanced/retirement_notice_windows.md',
    # 11_cost/ - 11 series (6 files)
    '11_canary_dual_write.md': '11_cost/canary_dual_write.md',
    '11_change_announcements.md': '11_cost/change_announcements.md',
    '11_cost_anomaly_alerts.md': '11_cost/anomaly_alerts.md',
    '11_requirements_backlog.md': '11_cost/requirements_backlog.md',
    '11_tier_rules.md': '11_cost/tier_rules.md',
    '11_workload_classification.md': '11_cost/workload_classification.md',
    # 12_audit/ - 12 series (5 files)
    '12_accountability_access.md': '12_audit/accountability_access.md',
    '12_api_compat_retention.md': '12_audit/api_compat_retention.md',
    '12_data_map_audit_export.md': '12_audit/data_map_export.md',
    '12_error_budget_lineage.md': '12_audit/error_budget_lineage.md',
    '12_masking_sampling.md': '12_audit/masking_sampling.md',
    # 13_delivery/ - 13 series (5 files)
    '13_deliverables_closeout.md': '13_delivery/deliverables_closeout.md',
    '13_metrics_risks_cadence.md': '13_delivery/metrics_risks_cadence.md',
    '13_operations_handover.md': '13_delivery/operations_handover.md',
    '13_pilot_launch.md': '13_delivery/pilot_launch.md',
    '13_training_enablement.md': '13_delivery/training_enablement.md',
    # 90_references/ - references (1 file)
    '90_references.md': '90_references/glossary.md',
}


# ============================================================================
# Helpers
# ============================================================================


def migrate_files(
    base_dir: Path, sections_dir: Path, mapping: Dict[str, str]
) -> List[Tuple[str, str]]:
    """Migrate files from sections/ to new structure."""
    migrated = []

    for old_name, new_path in mapping.items():
        old_path = sections_dir / old_name
        target_path = base_dir / new_path

        if not old_path.exists():
            print(f'[SKIP] Not found: {old_path}')
            continue

        # Create parent directory
        target_path.parent.mkdir(parents=True, exist_ok=True)

        # Move file
        shutil.move(str(old_path), str(target_path))
        print(f'[MOVE] {old_name} -> {new_path}')

        migrated.append(
            (str(old_path.relative_to(RESEARCH_DIR)), str(target_path.relative_to(RESEARCH_DIR)))
        )

    return migrated


def cleanup_sections_dir(sections_dir: Path) -> None:
    """Remove empty sections/ directory."""
    if sections_dir.exists():
        remaining = list(sections_dir.glob('*.md'))
        if not remaining:
            sections_dir.rmdir()
            print(f'[CLEANUP] Removed empty directory: {sections_dir}')
        else:
            print(f'[WARNING] {len(remaining)} files remain in {sections_dir}')


# ============================================================================
# Main
# ============================================================================


def main():
    """Execute Phase 2 migration."""
    print('=' * 80)
    print('Research Directory Migration - Phase 2')
    print('Migrating remaining 117 files from sections/ to new categories')
    print('=' * 80)

    # Migrate DolphinDB
    print('\n[*] Migrating DolphinDB files (80)...\n')
    dolphindb_migrated = migrate_files(DOLPHINDB_BASE, DOLPHINDB_SECTIONS, DOLPHINDB_PHASE2_MAPPING)
    print(f'\n[OK] DolphinDB: {len(dolphindb_migrated)} files migrated')

    # Migrate Governance
    print('\n[*] Migrating Governance files (37)...\n')
    governance_migrated = migrate_files(
        GOVERNANCE_BASE, GOVERNANCE_SECTIONS, GOVERNANCE_PHASE2_MAPPING
    )
    print(f'\n[OK] Governance: {len(governance_migrated)} files migrated')

    # Cleanup
    print('\n[*] Cleaning up...\n')
    cleanup_sections_dir(DOLPHINDB_SECTIONS)
    cleanup_sections_dir(GOVERNANCE_SECTIONS)

    # Summary
    total = len(dolphindb_migrated) + len(governance_migrated)
    print(f'\n{"=" * 80}')
    print(f'[DONE] Phase 2 migration complete: {total} files')
    print(f'       DolphinDB: {len(dolphindb_migrated)} files')
    print(f'       Governance: {len(governance_migrated)} files')
    print(f'{"=" * 80}\n')


if __name__ == '__main__':
    main()
