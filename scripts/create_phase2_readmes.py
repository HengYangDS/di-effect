#!/usr/bin/env python3
"""Create README files for all Phase 2 categories."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Config
# ============================================================================

RESEARCH_DIR = Path('docs/research')
DOLPHINDB_BASE = RESEARCH_DIR / 'vendors/dolphindb'
GOVERNANCE_BASE = RESEARCH_DIR / 'platform/governance'

DOLPHINDB_READMES = {
    '05_technical': {
        'title': '05. Technical Infrastructure',
        'description': 'Technical specifications, baselines, and infrastructure standards',
        'sections': [
            (
                'Capacity & Performance',
                ['capacity_baselines.md', 'baseline_load_test.md', 'risks_capacity.md'],
            ),
            (
                'Quality & Consistency',
                ['consistency_quality.md', 'validation_matrix.md', 'acceptance_optimizations.md'],
            ),
            ('Lifecycle & Security', ['lifecycle_tiers.md', 'security_access.md']),
            ('Reliability & Recovery', ['reliability_recovery.md', 'canary_rollback.md']),
            ('Reference & Planning', ['reference_blueprint.md', 'tactical_plan.md', 'org_raci.md']),
            ('Execution & Risk', ['execution_checklist.md', 'risk_migration.md']),
            ('Observability', ['observability_alerting.md']),
            ('Standards', ['schema_script_standards.md']),
        ],
    },
    '06_templates': {
        'title': '06. Templates & Examples',
        'description': 'DDL templates, stream processing examples, and code skeletons',
        'sections': [
            ('DDL Templates', ['ddl_cash_corp_actions.md', 'ddl_risk_nav.md', 'ddl_signals.md']),
            (
                'Streaming Templates',
                ['streaming_ddl_core.md', 'streaming_quality.md', 'streaming_sql_cep.md'],
            ),
            ('Stream Examples', ['stream_engine_examples.md']),
            ('Test Templates', ['load_test_skeleton.md']),
            ('Pipeline Templates', ['pipeline_skeleton.md', 'query_templates.md']),
        ],
    },
    '07_optimization': {
        'title': '07. Optimization & Tuning',
        'description': 'Performance tuning, query optimization, and advanced techniques',
        'sections': [
            ('Performance', ['performance_tuning.md', 'query_optimization.md']),
            ('Data Management', ['patch_backfill.md', 'pit_cdc.md']),
            ('Streaming', ['subscription_fault_tolerance.md']),
        ],
    },
    '08_operations': {
        'title': '08. Operations & Productization',
        'description': 'Operational procedures, release management, and production workflows',
        'sections': [
            ('Delivery & Production', ['delivery_flow.md', 'productization_service.md']),
            ('Data Management', ['ingest_standardization.md', 'metadata_isolation.md']),
            ('Release & Schema', ['release_management.md', 'schema_evolution.md']),
            ('Operations', ['runbook.md', 'sli_slo.md']),
        ],
    },
    '09_services': {
        'title': '09. Services & Interfaces',
        'description': 'Service contracts, APIs, quality standards, and testing',
        'sections': [
            ('Contracts & Versioning', ['contracts_versioning.md', 'service_interfaces.md']),
            ('Quality & Testing', ['quality_dictionary.md', 'testing_gates.md']),
            ('Audit & Isolation', ['audit_isolation.md']),
            ('Serving & Views', ['serving_views.md']),
            ('People & Process', ['people_improvement.md']),
        ],
    },
    '10_monitoring': {
        'title': '10. Monitoring & Capacity',
        'description': 'Monitoring dashboards, capacity planning, and resource governance',
        'sections': [
            ('Monitoring', ['dashboard.md', 'ops_scripts.md']),
            ('Capacity', ['capacity_estimation.md', 'partition_tuning.md']),
            ('Multi-Cluster', ['multi_cluster_collab.md']),
            ('Release & Testing', ['release_mechanism.md', 'regression_scenarios.md']),
            ('Governance', ['resource_governance.md']),
            ('Contracts & Dictionaries', ['interface_contracts.md', 'domain_dictionary.md']),
        ],
    },
    '11_integration': {
        'title': '11. Integration & Alignment',
        'description': 'Integration with DI+Effect, promotion checklists, and end-to-end flows',
        'sections': [
            ('DI+Effect Integration', ['alignment_di_effect.md']),
            ('Security & Catalog', ['catalog_security.md']),
            ('End-to-End', ['end_to_end_path.md']),
            ('Checklists', ['ops_checklists.md', 'promotion_checklist.md']),
        ],
    },
    '12_scale': {
        'title': '12. Scale & Multi-Environment',
        'description': 'Scaling strategies, multi-asset models, and multi-market deployments',
        'sections': [
            ('Scale Strategy', ['assumptions.md', 'scale_out_strategy.md']),
            ('Multi-Asset & Multi-Market', ['multi_asset_models.md', 'multi_market_dr.md']),
            ('Environment & Release', ['environment_release.md']),
            ('Data Management', ['index_late_data.md']),
            ('Governance & SLA', ['cost_ops_governance.md', 'sla_budget_gates.md']),
        ],
    },
    '13_export': {
        'title': '13. Export & Downstream',
        'description': 'Data export, downstream consumption, and training data pipelines',
        'sections': [
            ('Downstream', ['downstream_consumption.md']),
            ('Export Formats', ['exchange_formats.md']),
            ('Training Data', ['training_data.md']),
            ('Scale Strategy', ['scale_out_strategy.md']),
            ('Governance Notes', ['governance_templates_note.md']),
        ],
    },
    '14_diagnostics': {
        'title': '14. Diagnostics & Profiling',
        'description': 'Performance diagnostics, profiling, and troubleshooting',
        'sections': [
            ('Capacity & Throughput', ['capacity.md', 'import_throughput.md']),
            ('Performance', ['perf_profiling.md']),
            ('Multi-Model', ['multi_model_mapping.md']),
            ('Streaming CEP', ['streaming_cep.md']),
            ('Versioning', ['script_versioning.md']),
        ],
    },
}

GOVERNANCE_READMES = {
    '09_observability': {
        'title': '09. Observability & Data Management',
        'description': 'Observability, monitoring, security baselines, and data management',
        'sections': [
            ('Monitoring & Models', ['feature_model_monitoring.md']),
            ('Tenant & Security', ['tenant_onboarding.md', 'security_baseline.md']),
            ('Data Management', ['data_map_sync.md', 'schema_registry.md']),
            ('Resilience', ['anomaly_self_healing.md', 'chaos_drills.md']),
            ('Performance', ['caching_nearline.md']),
            ('SLA', ['sla_metrics.md']),
        ],
    },
    '10_advanced': {
        'title': '10. Advanced Governance',
        'description': 'Advanced governance procedures, cross-region strategies, and lifecycle management',
        'sections': [
            ('Change Management', ['change_freeze.md']),
            ('Testing & Drills', ['contract_tests.md', 'dependency_drills.md']),
            ('Cross-Region', ['cross_region_strategy.md']),
            ('Incident & Response', ['incident_response.md']),
            ('Lifecycle', ['key_lifecycle.md', 'retirement.md', 'retirement_notice_windows.md']),
            ('Platform & Portal', ['platform_value.md', 'portal_self_service.md']),
            ('Retention', ['retention_legal_hold.md']),
        ],
    },
    '11_cost': {
        'title': '11. Cost & Workload Management',
        'description': 'Cost optimization, workload classification, and resource tiering',
        'sections': [
            ('Deployment', ['canary_dual_write.md']),
            ('Communication', ['change_announcements.md']),
            ('Cost Management', ['anomaly_alerts.md']),
            ('Requirements', ['requirements_backlog.md']),
            ('Tiering & Classification', ['tier_rules.md', 'workload_classification.md']),
        ],
    },
    '12_audit': {
        'title': '12. Audit & Compliance',
        'description': 'Audit trails, data masking, compliance reporting, and accountability',
        'sections': [
            ('Access & Accountability', ['accountability_access.md']),
            ('API & Retention', ['api_compat_retention.md']),
            ('Data Map & Export', ['data_map_export.md']),
            ('Error Budgets', ['error_budget_lineage.md']),
            ('Masking & Sampling', ['masking_sampling.md']),
        ],
    },
    '13_delivery': {
        'title': '13. Delivery & Enablement',
        'description': 'Project delivery, operations handover, pilot launches, and training',
        'sections': [
            ('Deliverables', ['deliverables_closeout.md']),
            ('Metrics & Cadence', ['metrics_risks_cadence.md']),
            ('Handover', ['operations_handover.md']),
            ('Pilot', ['pilot_launch.md']),
            ('Training', ['training_enablement.md']),
        ],
    },
}


# ============================================================================
# Helpers
# ============================================================================


def generate_readme(title: str, description: str, sections: list, base_url: str) -> str:
    """Generate README content."""
    lines = [
        f'# {title}',
        '',
        description,
        '',
        '---',
        '',
        '## Documents',
        '',
    ]

    for section_title, files in sections:
        lines.append(f'### {section_title}')
        lines.append('')
        for file in files:
            name = file.replace('.md', '').replace('_', ' ').title()
            lines.append(f'- **[{name}]({file})**')
        lines.append('')

    lines.extend(
        [
            '---',
            '',
            '## Navigation',
            '',
            '- [← Back to parent](../README.md)',
            '- [← Back to research](../../README.md)'
            if 'dolphindb' in base_url
            else '- [← Back to research](../../../README.md)',
            '',
        ]
    )

    return '\n'.join(lines)


def create_readmes(base_path: Path, readmes_config: dict) -> int:
    """Create README files for all categories."""
    count = 0
    for dir_name, config in readmes_config.items():
        dir_path = base_path / dir_name
        readme_path = dir_path / 'README.md'

        if not dir_path.exists():
            print(f'[SKIP] Directory not found: {dir_path}')
            continue

        content = generate_readme(
            config['title'],
            config['description'],
            config['sections'],
            str(base_path),
        )

        readme_path.write_text(content, encoding='utf-8')
        print(f'[CREATE] {readme_path.relative_to(RESEARCH_DIR)}')
        count += 1

    return count


# ============================================================================
# Main
# ============================================================================


def main():
    """Create all Phase 2 README files."""
    print('=' * 80)
    print('Creating README files for Phase 2 categories')
    print('=' * 80)

    print('\n[*] Creating DolphinDB READMEs...\n')
    dolphindb_count = create_readmes(DOLPHINDB_BASE, DOLPHINDB_READMES)
    print(f'\n[OK] Created {dolphindb_count} DolphinDB READMEs')

    print('\n[*] Creating Governance READMEs...\n')
    governance_count = create_readmes(GOVERNANCE_BASE, GOVERNANCE_READMES)
    print(f'\n[OK] Created {governance_count} Governance READMEs')

    total = dolphindb_count + governance_count
    print(f'\n{"=" * 80}')
    print(f'[DONE] Created {total} README files')
    print(f'{"=" * 80}\n')


if __name__ == '__main__':
    main()
