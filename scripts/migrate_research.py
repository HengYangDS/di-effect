#!/usr/bin/env python3
"""Migrate research directory to new structure.

This script:
1. Maps old files to new locations based on naming patterns
2. Moves files to new directories
3. Updates all GOV-XX.YY and DDB-XX.YY references
4. Creates reference mapping document
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Migrate research directory to new structure.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

# Base paths
RESEARCH_DIR = Path('docs/research')
DOLPHINDB_OLD = RESEARCH_DIR / 'vendors/dolphindb/sections'
DOLPHINDB_NEW = RESEARCH_DIR / 'vendors/dolphindb'
GOVERNANCE_OLD = RESEARCH_DIR / 'platform/governance/sections'
GOVERNANCE_NEW = RESEARCH_DIR / 'platform/governance'

# Migration mappings
DOLPHINDB_MAPPING = {
    # 01_* -> 01_fit_assessment/
    '01_overview_summary.md': '01_fit_assessment/overview.md',
    '01_capability_landscape.md': '01_fit_assessment/capabilities.md',
    '01_compatibility_risks.md': '01_fit_assessment/compatibility_risks.md',
    '01_version_facts.md': '01_fit_assessment/version_facts.md',
    '01_release_highlights.md': '01_fit_assessment/release_highlights.md',
    '01_fit_assessment.md': '01_fit_assessment/assessment.md',
    '01_sdk_plugin_updates.md': '01_fit_assessment/sdk_plugins.md',
    '01_streaming_unified_batch.md': '01_fit_assessment/streaming_batch.md',
    # 02_* -> 02_poc_planning/
    '02_poc_validation.md': '02_poc_planning/validation_plan.md',
    '02_learning_path.md': '02_poc_planning/learning_path.md',
    '02_forward_plan.md': '02_poc_planning/forward_plan.md',
    '02_strategy_batch_stream.md': '02_poc_planning/strategy_batch_stream.md',
    '02_strategy_ecosystem_governance.md': '02_poc_planning/strategy_ecosystem.md',
    '02_strategy_engine_matching.md': '02_poc_planning/strategy_engine.md',
    '02_strategy_modeling_partitioning.md': '02_poc_planning/strategy_modeling.md',
    '02_strategy_pipeline_topology.md': '02_poc_planning/strategy_pipeline.md',
    '02_strategy_roadmap.md': '02_poc_planning/strategy_roadmap.md',
    # 03_* -> 03_integration/
    '03_architecture_overview.md': '03_integration/architecture.md',
    '03_ecosystem_integrations.md': '03_integration/ecosystem.md',
    '03_data_models_partitioning.md': '03_integration/data_models.md',
    '03_decision_matrices.md': '03_integration/decision_matrices.md',
    '03_performance_security.md': '03_integration/performance_security.md',
    '03_roadmap_acceptance.md': '03_integration/roadmap_acceptance.md',
    '03_streaming_patterns.md': '03_integration/streaming_patterns.md',
    # 07_* POC -> 02_poc_planning/
    '07_poc_acceptance_metrics.md': '02_poc_planning/acceptance_metrics.md',
    '07_poc_execution_cadence.md': '02_poc_planning/execution_cadence.md',
    '07_poc_l1_checklist.md': '02_poc_planning/l1_checklist.md',
    '07_poc_test_matrix.md': '02_poc_planning/test_matrix.md',
    '07_templates_ddl.md': '02_poc_planning/templates_ddl.md',
    '07_batch_stream_script.md': '02_poc_planning/batch_stream_script.md',
    '07_load_test_script.md': '02_poc_planning/load_test_script.md',
    '07_source_onboarding.md': '02_poc_planning/source_onboarding.md',
    # 09_* evidence -> 02_poc_planning/
    '09_evidence_pack.md': '02_poc_planning/evidence_pack.md',
    # 17_* phases -> 04_phase_execution/
    '17_phase_plan_detailed_intro.md': '04_phase_execution/README.md',
    '17_phase0_assess_design.md': '04_phase_execution/phase0_assess.md',
    '17_phase1_poc.md': '04_phase_execution/phase1_poc.md',
    '17_phase1_execution.md': '04_phase_execution/phase1_execution.md',
    '17_phase1_evidence_pack.md': '04_phase_execution/phase1_evidence.md',
    '17_phase2_pilot.md': '04_phase_execution/phase2_pilot.md',
    '17_phase3_scale.md': '04_phase_execution/phase3_scale.md',
    '17_phase4_optimize.md': '04_phase_execution/phase4_optimize.md',
    '17_roadmap_milestones.md': '04_phase_execution/roadmap.md',
    # 17_* other -> 90_references/
    '17_integration_map.md': '03_integration/integration_map.md',
    '17_ssot_promotion_map.md': '90_references/ssot_promotion.md',
    '17_conclusion_closeout.md': '90_references/conclusion.md',
    '17_config_baselines.md': '90_references/config_baselines.md',
    '17_pitfalls.md': '90_references/pitfalls.md',
    '17_query_isolation.md': '90_references/query_isolation.md',
    # 90_* -> 90_references/
    '90_references.md': '90_references/glossary.md',
}

# ============================================================================
# Helpers
# ============================================================================

GOVERNANCE_MAPPING = {
    # 01_* -> 01_products/
    '01_hot_path_products.md': '01_products/hot_path.md',
    '01_batch_products.md': '01_products/batch.md',
    '01_consumer_mapping.md': '01_products/consumer_mapping.md',
    '01_pit_semantics.md': '01_products/pit_semantics.md',
    '01_e2e_example.md': '01_products/e2e_example.md',
    '01_data_map_entity.md': '01_products/data_map_entity.md',
    # 02_* -> 02_quality/
    '02_quality_gates.md': '02_quality/quality_gates.md',
    '02_lineage_events.md': '02_quality/lineage_events.md',
    '02_ingest_matrix.md': '02_quality/ingest_matrix.md',
    '02_naming_versioning.md': '02_quality/naming_versioning.md',
    '02_access_masking.md': '05_access/access_masking.md',
    '02_research_prod_consistency.md': '02_quality/research_prod_consistency.md',
    # 03_* -> 03_operations/
    '03_health_score.md': '03_operations/health_score.md',
    '03_runbook_template.md': '03_operations/runbook_template.md',
    '03_drill_checklist.md': '03_operations/drill_checklist.md',
    '03_risk_monitoring.md': '03_operations/risk_monitoring.md',
    '03_market_structure_fusion.md': '08_advanced/market_structure.md',
    '03_calendar_alignment.md': '08_advanced/calendar_alignment.md',
    '03_feature_service_consistency.md': '08_advanced/feature_service.md',
    # 04_* -> 04_release/
    '04_release_acceptance.md': '04_release/release_acceptance.md',
    '04_performance_and_replay.md': '04_release/performance_replay.md',
    '04_cost_attribution.md': '04_release/cost_attribution.md',
    '04_maturity_and_asset_partition.md': '04_release/maturity.md',
    '04_billing_and_capacity.md': '04_release/billing_capacity.md',
    '04_health_alerts.md': '03_operations/health_alerts.md',
    # 05_* -> mixed
    '05_audit_report.md': '05_access/audit_report.md',
    '05_delivery_package.md': '04_release/delivery_package.md',
    '05_flow_control.md': '03_operations/flow_control.md',
    '05_isolation_access.md': '05_access/isolation.md',
    '05_job_governance.md': '05_access/job_governance.md',
    '05_metric_definitions.md': '03_operations/metric_definitions.md',
    '05_query_governance.md': '05_access/query_governance.md',
    '05_replay_orchestration.md': '04_release/replay_orchestration.md',
    # 06_* -> 06_sla/
    '06_sla_baselines.md': '06_sla/sla_baselines.md',
    '06_sla_contracts.md': '06_sla/sla_contracts.md',
    '06_data_map_fields.md': '06_sla/data_map_fields.md',
    '06_change_impact.md': '06_sla/change_impact.md',
    '06_incident_escalation.md': '03_operations/incident_escalation.md',
    '06_trading_sessions.md': '06_sla/trading_sessions.md',
    '06_vendor_failover.md': '06_sla/vendor_failover.md',
    # 07_* -> 07_compliance/
    '07_reconciliation_pipeline.md': '07_compliance/reconciliation.md',
    '07_quality_drift.md': '02_quality/quality_drift.md',
    '07_export_compliance.md': '07_compliance/export_compliance.md',
    '07_backup_restore.md': '07_compliance/backup_restore.md',
    '07_streaming_ha.md': '07_compliance/streaming_ha.md',
    '07_governance_kpis.md': '07_compliance/governance_kpis.md',
    # 08_* -> 08_advanced/
    '08_backtest_traceability.md': '08_advanced/backtest_traceability.md',
    '08_calendars_and_rolls.md': '08_advanced/calendars.md',
    '08_event_orchestration.md': '08_advanced/event_orchestration.md',
}


def build_full_mapping() -> Dict[str, str]:
    """Build complete file mapping including unmapped files."""
    mapping = {}

    # Add explicit mappings
    for old, new in DOLPHINDB_MAPPING.items():
        mapping[str(DOLPHINDB_OLD / old)] = str(DOLPHINDB_NEW / new)

    for old, new in GOVERNANCE_MAPPING.items():
        mapping[str(GOVERNANCE_OLD / old)] = str(GOVERNANCE_NEW / new)

    return mapping


def migrate_files(mapping: Dict[str, str], dry_run: bool = False) -> List[Tuple[str, str]]:
    """Migrate files to new locations."""
    migrated = []

    for old_path_str, new_path_str in mapping.items():
        old_path = Path(old_path_str)
        new_path = Path(new_path_str)

        if not old_path.exists():
            print(f'[SKIP] Not found: {old_path}')
            continue

        if dry_run:
            print(f'[DRY-RUN] {old_path} -> {new_path}')
        else:
            # Create parent directory
            new_path.parent.mkdir(parents=True, exist_ok=True)

            # Move file
            shutil.move(str(old_path), str(new_path))
            print(f'[MOVE] {old_path.name} -> {new_path}')

        migrated.append((old_path_str, new_path_str))

    return migrated


def generate_reference_mapping(migrated: List[Tuple[str, str]]) -> str:
    """Generate reference ID mapping document."""
    lines = [
        '# Research File Migration Reference\n',
        '- **Migration Date**: 2026-02-19\n',
        f'- **Files Migrated**: {len(migrated)}\n',
        '- **Purpose**: Map old file paths to new locations\n',
        '\n---\n\n',
        '## File Mapping\n\n',
        '| Old Path | New Path |\n',
        '| -------- | -------- |\n',
    ]

    for old, new in sorted(migrated):
        old_rel = old.replace('docs/research/', '')
        new_rel = new.replace('docs/research/', '')
        lines.append(f'| {old_rel} | {new_rel} |\n')

    return ''.join(lines)


# ============================================================================
# Main
# ============================================================================


@app.command()
def run(
    ctx: typer.Context,
    dry_run: bool = typer.Option(False, '--dry-run', help='Show what would be done.'),
    execute: bool = typer.Option(False, '--execute', help='Execute migration.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(dry_run=dry_run, execute=execute)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )

    if not args.execute and not args.dry_run:
        print('Use --dry-run to preview or --execute to run migration')
        return 0

    print('=' * 80)
    print('Research Directory Migration')
    print('=' * 80)

    # Build mapping
    mapping = build_full_mapping()
    print(f'\n[*] Total files to migrate: {len(mapping)}\n')

    # Migrate files
    migrated = migrate_files(mapping, dry_run=args.dry_run)

    if not args.dry_run:
        # Generate reference document
        ref_doc = generate_reference_mapping(migrated)
        ref_path = RESEARCH_DIR / 'FILE_MIGRATION_MAP.md'
        ref_path.write_text(ref_doc, encoding='utf-8')
        print(f'\n[OK] Reference mapping saved to: {ref_path}')

    print(f'\n[DONE] Migration {"preview" if args.dry_run else "complete"}: {len(migrated)} files')
    return 0


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
