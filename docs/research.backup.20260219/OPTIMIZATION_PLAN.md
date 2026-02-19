# Research Directory Optimization Plan

- **Status**: Planning
- **Created**: 2026-02-19
- **Goal**: Transform research directory from 218 scattered files into organized, readable knowledge base

---

## Current Problems

### Organization (Critical)
- ❌ 218 files in flat `sections/` directories
- ❌ No hierarchical structure
- ❌ Inconsistent naming (01_, 02_ prefixes without clear grouping)
- ❌ Governance has ~140 files but minimal categorization

### Logic (High)
- ❌ Complex GOV-XX.YY / DDB-XX.YY reference system
- ❌ Unclear dependencies between documents
- ❌ Phase 0-4 plans scattered across files
- ❌ Research vs SSOT boundary confusion

### Readability (Critical)
- ❌ Difficult navigation
- ❌ Repeated content across files
- ❌ No executive summaries
- ❌ Acronym and reference ID overload

---

## Proposed Structure

### New Hierarchy

```
docs/research/
├── README.md                           # Executive summary + navigation
├── OPTIMIZATION_PLAN.md                # This file
│
├── vendors/
│   └── dolphindb/
│       ├── README.md                   # DolphinDB evaluation summary
│       ├── 00_EXECUTIVE_SUMMARY.md     # Quick decision guide
│       ├── 01_fit_assessment/          # Capability and compatibility
│       │   ├── README.md
│       │   ├── overview.md
│       │   ├── capabilities.md
│       │   ├── compatibility_risks.md
│       │   ├── version_facts.md
│       │   └── release_highlights.md
│       ├── 02_poc_planning/            # POC execution
│       │   ├── README.md
│       │   ├── validation_plan.md
│       │   ├── acceptance_metrics.md
│       │   ├── evidence_pack.md
│       │   └── learning_path.md
│       ├── 03_integration/             # Ecosystem and tooling
│       │   ├── README.md
│       │   ├── ecosystem.md
│       │   ├── integration_map.md
│       │   └── architecture.md
│       ├── 04_phase_execution/         # Detailed phase plans
│       │   ├── README.md
│       │   ├── phase0_assess.md
│       │   ├── phase1_poc.md
│       │   ├── phase2_pilot.md
│       │   ├── phase3_scale.md
│       │   └── phase4_optimize.md
│       └── 90_references/
│           ├── glossary.md
│           ├── roadmap.md
│           └── ssot_promotion.md
│
└── platform/
    └── governance/
        ├── README.md                   # Governance framework summary
        ├── 00_EXECUTIVE_SUMMARY.md     # Quick reference
        ├── 01_products/                # Data product standards
        │   ├── README.md
        │   ├── hot_path.md
        │   ├── batch.md
        │   ├── consumer_mapping.md
        │   ├── pit_semantics.md
        │   └── e2e_example.md
        ├── 02_quality/                 # Quality and lineage
        │   ├── README.md
        │   ├── quality_gates.md
        │   ├── quality_drift.md
        │   ├── lineage_events.md
        │   ├── ingest_matrix.md
        │   └── naming_versioning.md
        ├── 03_operations/              # Operations and runbooks
        │   ├── README.md
        │   ├── health_score.md
        │   ├── health_alerts.md
        │   ├── runbook_template.md
        │   ├── drill_checklist.md
        │   ├── risk_monitoring.md
        │   └── incident_escalation.md
        ├── 04_release/                 # Release management
        │   ├── README.md
        │   ├── release_acceptance.md
        │   ├── delivery_package.md
        │   ├── maturity.md
        │   └── performance_replay.md
        ├── 05_access/                  # Access and security
        │   ├── README.md
        │   ├── access_masking.md
        │   ├── isolation.md
        │   ├── audit_report.md
        │   ├── security_baseline.md
        │   └── job_governance.md
        ├── 06_sla/                     # SLA and contracts
        │   ├── README.md
        │   ├── sla_baselines.md
        │   ├── sla_contracts.md
        │   ├── trading_sessions.md
        │   ├── data_map_fields.md
        │   ├── change_impact.md
        │   └── vendor_failover.md
        ├── 07_compliance/              # Compliance and reconciliation
        │   ├── README.md
        │   ├── reconciliation.md
        │   ├── export_compliance.md
        │   ├── backup_restore.md
        │   ├── streaming_ha.md
        │   └── governance_kpis.md
        ├── 08_advanced/                # Advanced topics
        │   ├── README.md
        │   ├── backtest_traceability.md
        │   ├── calendars.md
        │   ├── event_orchestration.md
        │   └── market_structure.md
        └── 90_references/
            ├── glossary.md
            ├── tier_rules.md
            └── policy_placeholders.md
```

---

## Optimization Phases

### Phase 1: Structure Reorganization (2-3 hours)
1. Create new directory hierarchy
2. Move and rename files
3. Update all internal references
4. Create category README files

### Phase 2: Content Consolidation (2-3 hours)
1. Merge duplicate content
2. Create executive summaries
3. Simplify reference system
4. Add navigation aids

### Phase 3: Documentation Enhancement (1-2 hours)
1. Add quick start guides
2. Create decision trees
3. Add visual aids (Mermaid diagrams)
4. Improve cross-references

### Phase 4: Integration with SSOT (1 hour)
1. Clarify research vs SSOT boundaries
2. Add promotion criteria
3. Link to related SSOT docs
4. Create migration guide

---

## Success Criteria

### Organization
- ✅ Max 3-level directory depth
- ✅ Clear categorization (by topic, not prefix)
- ✅ < 20 files per directory
- ✅ Consistent naming across categories

### Logic
- ✅ Clear document dependencies
- ✅ Simplified reference system (category-based, not ID-based)
- ✅ Single source for each concept
- ✅ Clear research → SSOT promotion path

### Readability
- ✅ Executive summary for each category
- ✅ Navigation < 3 clicks to any document
- ✅ Glossary for all acronyms
- ✅ Visual decision trees for complex decisions

---

## Implementation Plan

### Step 1: Backup Current State
```bash
cp -r docs/research docs/research.backup.20260219
```

### Step 2: Create New Structure
```bash
# Create new directories
mkdir -p docs/research/vendors/dolphindb/{00_executive,01_fit_assessment,02_poc_planning,03_integration,04_phase_execution,90_references}
mkdir -p docs/research/platform/governance/{00_executive,01_products,02_quality,03_operations,04_release,05_access,06_sla,07_compliance,08_advanced,90_references}
```

### Step 3: Migration Script
Create automated migration script to:
1. Map old files to new locations
2. Update all GOV-XX.YY / DDB-XX.YY references
3. Generate category README files
4. Validate all links

### Step 4: Validation
1. Check all internal links
2. Verify no duplicate content
3. Test navigation paths
4. Review executive summaries

---

## Risk Mitigation

### Risks
1. **Breaking existing references**: Many files reference GOV-XX.YY / DDB-XX.YY
   - Mitigation: Create reference mapping document
   - Keep old IDs as anchors in new files

2. **Content loss**: 218 files to reorganize
   - Mitigation: Backup before starting
   - Git history preserves all changes

3. **Inconsistent migration**: Manual work error-prone
   - Mitigation: Automated migration script
   - Checklist for validation

---

## Timeline

| Phase | Duration | Effort |
|-------|----------|--------|
| Phase 1: Structure | 2-3 hours | High |
| Phase 2: Content | 2-3 hours | High |
| Phase 3: Enhancement | 1-2 hours | Medium |
| Phase 4: Integration | 1 hour | Low |
| **Total** | **6-9 hours** | **High** |

---

## Next Steps

1. Review and approve this plan
2. Create backup of current state
3. Execute Phase 1 (structure reorganization)
4. Review and iterate
5. Execute remaining phases
6. Git commit and document changes
