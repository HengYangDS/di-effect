#!/bin/bash
cd docs/research/platform/governance

# 02_quality
cat > 02_quality/README.md << 'EOF'
# Quality & Lineage

**Category**: 02 - Quality & Lineage
**Documents**: quality_gates.md, lineage_events.md, ingest_matrix.md, naming_versioning.md, research_prod_consistency.md, quality_drift.md

Standards for data quality validation, lineage tracking, and metadata management.
EOF

# 03_operations
cat > 03_operations/README.md << 'EOF'
# Operations & Runbooks

**Category**: 03 - Operations
**Documents**: health_score.md, health_alerts.md, runbook_template.md, drill_checklist.md, risk_monitoring.md, incident_escalation.md, flow_control.md, metric_definitions.md

Operational standards, runbooks, health monitoring, and incident management.
EOF

# 04_release
cat > 04_release/README.md << 'EOF'
# Release Management

**Category**: 04 - Release Management
**Documents**: release_acceptance.md, delivery_package.md, maturity.md, performance_replay.md, cost_attribution.md, billing_capacity.md, replay_orchestration.md

Release gates, evidence packs, and deployment standards.
EOF

# 05_access
cat > 05_access/README.md << 'EOF'
# Access & Security

**Category**: 05 - Access & Security
**Documents**: access_masking.md, isolation.md, audit_report.md, job_governance.md, query_governance.md

Access controls, security policies, and audit standards.
EOF

# 06_sla
cat > 06_sla/README.md << 'EOF'
# SLA & Contracts

**Category**: 06 - SLA & Contracts
**Documents**: sla_baselines.md, sla_contracts.md, data_map_fields.md, change_impact.md, trading_sessions.md, vendor_failover.md

SLA definitions, data contracts, and service agreements.
EOF

# 07_compliance
cat > 07_compliance/README.md << 'EOF'
# Compliance & Reconciliation

**Category**: 07 - Compliance
**Documents**: reconciliation.md, export_compliance.md, backup_restore.md, streaming_ha.md, governance_kpis.md

Compliance standards, reconciliation procedures, and regulatory requirements.
EOF

# 08_advanced
cat > 08_advanced/README.md << 'EOF'
# Advanced Topics

**Category**: 08 - Advanced Topics
**Documents**: backtest_traceability.md, calendars.md, event_orchestration.md, market_structure.md, calendar_alignment.md, feature_service.md

Advanced governance topics for specialized use cases.
EOF

# 90_references
cat > 90_references/README.md << 'EOF'
# Governance References

**Category**: 90 - References
**Supporting materials**: glossary, tier rules, policy placeholders

Reference documentation and supporting materials.
EOF

echo "README files created for governance categories"
