# REGISTRY - Document Registry (SSOT)

- **Last Updated**: 2026-03-23
- **Status**: Active
- **Role**: SSOT registry view
- **Owner**: Architecture Committee
- **Reference map**: [SSOT Index](README.md)

## Purpose

> **Section Goal**: Provide a single human-readable registry view for SSOT docs.

The canonical machine-readable source of truth is `docs/_meta/registry.toml`.
`REGISTRY.md` is a derived view generated from that registry and must not be edited by hand.

---

## Doc ID Scheme

> **Section Goal**: Define stable identifiers that do not change on rename.

| Code | Domain | Example | Notes |
| ---- | ------ | ------- | ----- |
| ROOT | SSOT Root | `DOC-ROOT-001` | Path/domain mapping from taxonomy |
| CORE | Core Design | `DOC-CORE-001` | Path/domain mapping from taxonomy |
| ADR | Architecture Decisions | `DOC-ADR-001` | Path/domain mapping from taxonomy |
| GUIDE | Guides | `DOC-GUIDE-001` | Path/domain mapping from taxonomy |
| DATA | Data Platform | `DOC-DATA-001` | Path/domain mapping from taxonomy |
| PLAN | Planning | `DOC-PLAN-001` | Path/domain mapping from taxonomy |

Rules:

- Doc IDs are stable; never reuse or renumber them.
- File names may change, but Doc IDs remain fixed.
- Update the TOML registry and regenerate this view instead of editing tables manually.

---

## Domain Map (Path Prefixes)

> **Section Goal**: Provide a single SSOT map from path prefixes to domains.

| Code | Path Prefix | Example |
| ---- | ----------- | ------- |
| ROOT | (root) | README.md |
| CORE | core/ |  |
| ADR | adr/ | adr/ADR_CODE_LINKS.md |
| GUIDE | guides/ | guides/README.md |
| DATA | guides/data-platform/ | guides/data-platform/01_DSL.md |
| PLAN | planning/ | planning/00/01_ECOSYSTEM_PLAN.md |

Rules:

- Longest prefix wins when multiple prefixes match.
- Domain ownership and prefixes are defined in `docs/_meta/taxonomy.toml`.

---

## Governance

> **Section Goal**: Enforce SSOT, MECE, and deterministic updates.

- Every document under `docs/ssot` must appear in the TOML registry.
- Index files are views; they must not introduce new sources of truth.
- Prefer linking to canonical files; use `docs/_meta/redirects.toml` for migration compatibility.
- Status values in this view are derived from the canonical registry records.

---

## Registry

### SSOT Root

| Doc ID | Path | Role | Status | Notes |
| ------ | ---- | ---- | ------ | ----- |
| DOC-ROOT-003 | README.md | Index | Active | Main entry point and navigation |
| DOC-ROOT-024 | _generated/governance_mapping.md | Spec | Active |  |
| DOC-ROOT-025 | _generated/quality_tooling_inventory.md | Spec | Active |  |
| DOC-ROOT-026 | architecture/00_FRAMEWORK_OVERVIEW.md | Spec | Active |  |
| DOC-ROOT-027 | architecture/01_ARCHITECTURE_LAYERS.md | Spec | Active |  |
| DOC-ROOT-028 | architecture/02_TYPE_SYSTEM.md | Spec | Active |  |
| DOC-ROOT-029 | architecture/03_IMPLEMENTATION_REFERENCE.md | Spec | Active |  |
| DOC-ROOT-030 | architecture/04_LIFECYCLE_AND_DIAGNOSTICS.md | Spec | Active |  |
| DOC-ROOT-031 | architecture/05_IMPLEMENTATION_ROADMAP.md | Spec | Active |  |
| DOC-ROOT-032 | architecture/README.md | Index | Active |  |
| DOC-ROOT-016 | dec/01_OPEN_SPEC_GOVERNANCE.md | ADR | Active | DEC-01 OpenSpec governance |
| DOC-ROOT-017 | dec/02_ARCHITECTURE_TOOLING_STRUCTURIZR.md | ADR | Active | DEC-02 Structurizr tooling decision |
| DOC-ROOT-018 | dec/03_ARCHITECTURE_TOOLING_LIKEC4.md | ADR | Active | DEC-03 LikeC4 tooling decision |
| DOC-ROOT-019 | dec/04_ARCHITECTURE_CHECKS_PYTHON.md | ADR | Active | DEC-04 Python checks decision |
| DOC-ROOT-020 | dec/05_SUPERSEDED_SDD_TOOLING_SELECTION.md | ADR | Active | DEC-05 superseded SDD selection |
| DOC-ROOT-021 | dec/06_ENTERPRISE_AGENTIC_CONTROL_PLANE.md | ADR | Active | DEC-06 enterprise control plane |
| DOC-ROOT-022 | dec/07_PROVIDER_BOUNDARY_AND_SINGLE_MASTER_ENFORCEMENT.md | ADR | Active | DEC-07 provider boundary enforcement |
| DOC-ROOT-023 | dec/08_OPENSPEC_ONLY_SDD_TOOLCHAIN.md | ADR | Active | DEC-08 OpenSpec-only SDD toolchain |
| DOC-ROOT-015 | dec/README.md | Index | Active | DEC index and navigation |
| DOC-ROOT-033 | onboarding/contributing.md | Spec | Active |  |
| DOC-ROOT-034 | onboarding/doc-structure.md | Spec | Active |  |
| DOC-ROOT-035 | onboarding/getting-started.md | Spec | Active |  |
| DOC-ROOT-036 | onboarding/guidelines-overview.md | Spec | Active |  |
| DOC-ROOT-037 | onboarding/how-to-read.md | Spec | Active |  |
| DOC-ROOT-038 | onboarding/rules-overview.md | Spec | Active |  |
| DOC-ROOT-039 | operations/agentic-workspace.md | Spec | Active |  |
| DOC-ROOT-040 | operations/blueprint/01_CURRENT_STATE_FULL_PICTURE_PLAIN_LANGUAGE.md | Spec | Active |  |
| DOC-ROOT-041 | operations/blueprint/02_TARGET_END_STATE_PERFECT_DESIGN.md | Spec | Active |  |
| DOC-ROOT-042 | operations/blueprint/03_DOCOS_DESIGN.md | Spec | Active |  |
| DOC-ROOT-043 | operations/blueprint/03_IMPLEMENTATION_PROGRAM_AND_LEGACY_ERASURE.md | Spec | Active |  |
| DOC-ROOT-044 | operations/blueprint/04_IDE_ADAPTER_STRATEGY_PYCHARM_VSCODE.md | Spec | Active |  |
| DOC-ROOT-045 | operations/blueprint/05_TOOL_CAPABILITY_CONTRACT_OPENSPEC.md | Spec | Active |  |
| DOC-ROOT-046 | operations/blueprint/06_W0_BASELINE_FREEZE_CONFLICT_MATRIX.md | Spec | Active |  |
| DOC-ROOT-047 | operations/blueprint/07_EXECUTION_WAVE_STATUS_AND_NEXT_BATCH.md | Spec | Active |  |
| DOC-ROOT-048 | operations/blueprint/08_P2_P3_STABILITY_WINDOW_AND_DOC_GOVERNANCE_PLAYBOOK.md | Spec | Active |  |
| DOC-ROOT-049 | operations/blueprint/09_P4_MASTER_SWITCH_LIVE_VERIFICATION.md | Spec | Active |  |
| DOC-ROOT-050 | operations/blueprint/10_P4_MASTER_SWITCH_SNAPSHOT_RUNBOOK.md | Spec | Active |  |
| DOC-ROOT-051 | operations/blueprint/11_P4_OPS_CYCLE_LIVE_VERIFICATION.md | Spec | Active |  |
| DOC-ROOT-052 | operations/blueprint/12_P5_P6_ACTIVE_SCOPE_GUARD_AND_PROVIDER_CONTRACT_DECOUPLING.md | Spec | Active |  |
| DOC-ROOT-053 | operations/blueprint/13_P6_LEGACY_THEME_PRUNING_ROADMAP.md | Spec | Active |  |
| DOC-ROOT-054 | operations/blueprint/14_P6_LEGACY_ARCHIVE_CANDIDATE_QUEUE.md | Spec | Active |  |
| DOC-ROOT-055 | operations/blueprint/15_P8_FINAL_ACCEPTANCE_AND_BASELINE_FREEZE.md | Spec | Active |  |
| DOC-ROOT-056 | operations/blueprint/17_RUN_MODE_OPERATIONS_AND_SLO.md | Spec | Active |  |
| DOC-ROOT-057 | operations/blueprint/18_WEEKLY_RUN_MODE_REPORT_TEMPLATE.md | Spec | Active |  |
| DOC-ROOT-058 | operations/blueprint/19_MONTHLY_FULL_CHAIN_REHEARSAL_2026_03.md | Spec | Active |  |
| DOC-ROOT-059 | operations/blueprint/20_BLUEPRINT_AUTHORITY_AND_HISTORICAL_ENTRY_MAP.md | Spec | Active |  |
| DOC-ROOT-060 | operations/blueprint/21_PROBLEM_TRIGGERED_EXECUTION_AND_HANDOFF_HARDENING_PLAN.md | Spec | Active |  |
| DOC-ROOT-061 | operations/blueprint/README.md | Index | Active |  |
| DOC-ROOT-062 | operations/ci-checklist.md | Spec | Active |  |
| DOC-ROOT-063 | operations/ci-contract.md | Spec | Active |  |
| DOC-ROOT-064 | operations/deployment-checklist.md | Spec | Active |  |
| DOC-ROOT-065 | operations/notice.md | Spec | Active |  |
| DOC-ROOT-066 | operations/registry-guide.md | Spec | Active |  |
| DOC-ROOT-067 | operations/release/CHANGELOG.md | Spec | Active |  |
| DOC-ROOT-068 | operations/release/GITLAB_RELEASE_GUIDE.md | Spec | Active |  |
| DOC-ROOT-069 | operations/release/README.md | Index | Active |  |
| DOC-ROOT-070 | operations/release/RELEASE_NOTES_v0.3.0.md | Spec | Active |  |
| DOC-ROOT-071 | portal/README.md | Index | Active |  |
| DOC-ROOT-176 | research/README.md | Index | Active |  |
| DOC-ROOT-072 | research/creative_mode_template.md | Spec | Active |  |
| DOC-ROOT-073 | research/legacy_control_plane_operating_model_v1.md | Spec | Active |  |
| DOC-ROOT-080 | research/platform/governance/01_products/README.md | Index | Active |  |
| DOC-ROOT-074 | research/platform/governance/01_products/batch.md | Spec | Active |  |
| DOC-ROOT-075 | research/platform/governance/01_products/consumer_mapping.md | Spec | Active |  |
| DOC-ROOT-076 | research/platform/governance/01_products/data_map_entity.md | Spec | Active |  |
| DOC-ROOT-077 | research/platform/governance/01_products/e2e_example.md | Spec | Active |  |
| DOC-ROOT-078 | research/platform/governance/01_products/hot_path.md | Spec | Active |  |
| DOC-ROOT-079 | research/platform/governance/01_products/pit_semantics.md | Spec | Active |  |
| DOC-ROOT-086 | research/platform/governance/02_quality/README.md | Index | Active |  |
| DOC-ROOT-081 | research/platform/governance/02_quality/ingest_matrix.md | Spec | Active |  |
| DOC-ROOT-082 | research/platform/governance/02_quality/lineage_events.md | Spec | Active |  |
| DOC-ROOT-083 | research/platform/governance/02_quality/naming_versioning.md | Spec | Active |  |
| DOC-ROOT-084 | research/platform/governance/02_quality/quality_drift.md | Spec | Active |  |
| DOC-ROOT-085 | research/platform/governance/02_quality/quality_gates.md | Spec | Active |  |
| DOC-ROOT-087 | research/platform/governance/02_quality/research_prod_consistency.md | Spec | Active |  |
| DOC-ROOT-094 | research/platform/governance/03_operations/README.md | Index | Active |  |
| DOC-ROOT-088 | research/platform/governance/03_operations/drill_checklist.md | Spec | Active |  |
| DOC-ROOT-089 | research/platform/governance/03_operations/flow_control.md | Spec | Active |  |
| DOC-ROOT-090 | research/platform/governance/03_operations/health_alerts.md | Spec | Active |  |
| DOC-ROOT-091 | research/platform/governance/03_operations/health_score.md | Spec | Active |  |
| DOC-ROOT-092 | research/platform/governance/03_operations/incident_escalation.md | Spec | Active |  |
| DOC-ROOT-093 | research/platform/governance/03_operations/metric_definitions.md | Spec | Active |  |
| DOC-ROOT-095 | research/platform/governance/03_operations/risk_monitoring.md | Spec | Active |  |
| DOC-ROOT-096 | research/platform/governance/03_operations/runbook_template.md | Spec | Active |  |
| DOC-ROOT-102 | research/platform/governance/04_release/README.md | Index | Active |  |
| DOC-ROOT-097 | research/platform/governance/04_release/billing_capacity.md | Spec | Active |  |
| DOC-ROOT-098 | research/platform/governance/04_release/cost_attribution.md | Spec | Active |  |
| DOC-ROOT-099 | research/platform/governance/04_release/delivery_package.md | Spec | Active |  |
| DOC-ROOT-100 | research/platform/governance/04_release/maturity.md | Spec | Active |  |
| DOC-ROOT-101 | research/platform/governance/04_release/performance_replay.md | Spec | Active |  |
| DOC-ROOT-103 | research/platform/governance/04_release/release_acceptance.md | Spec | Active |  |
| DOC-ROOT-104 | research/platform/governance/04_release/replay_orchestration.md | Spec | Active |  |
| DOC-ROOT-110 | research/platform/governance/05_access/README.md | Index | Active |  |
| DOC-ROOT-105 | research/platform/governance/05_access/access_masking.md | Spec | Active |  |
| DOC-ROOT-106 | research/platform/governance/05_access/audit_report.md | Spec | Active |  |
| DOC-ROOT-107 | research/platform/governance/05_access/isolation.md | Spec | Active |  |
| DOC-ROOT-108 | research/platform/governance/05_access/job_governance.md | Spec | Active |  |
| DOC-ROOT-109 | research/platform/governance/05_access/query_governance.md | Spec | Active |  |
| DOC-ROOT-113 | research/platform/governance/06_sla/README.md | Index | Active |  |
| DOC-ROOT-111 | research/platform/governance/06_sla/change_impact.md | Spec | Active |  |
| DOC-ROOT-112 | research/platform/governance/06_sla/data_map_fields.md | Spec | Active |  |
| DOC-ROOT-114 | research/platform/governance/06_sla/sla_baselines.md | Spec | Active |  |
| DOC-ROOT-115 | research/platform/governance/06_sla/sla_contracts.md | Spec | Active |  |
| DOC-ROOT-116 | research/platform/governance/06_sla/trading_sessions.md | Spec | Active |  |
| DOC-ROOT-117 | research/platform/governance/06_sla/vendor_failover.md | Spec | Active |  |
| DOC-ROOT-121 | research/platform/governance/07_compliance/README.md | Index | Active |  |
| DOC-ROOT-118 | research/platform/governance/07_compliance/backup_restore.md | Spec | Active |  |
| DOC-ROOT-119 | research/platform/governance/07_compliance/export_compliance.md | Spec | Active |  |
| DOC-ROOT-120 | research/platform/governance/07_compliance/governance_kpis.md | Spec | Active |  |
| DOC-ROOT-122 | research/platform/governance/07_compliance/reconciliation.md | Spec | Active |  |
| DOC-ROOT-123 | research/platform/governance/07_compliance/streaming_ha.md | Spec | Active |  |
| DOC-ROOT-130 | research/platform/governance/08_advanced/README.md | Index | Active |  |
| DOC-ROOT-124 | research/platform/governance/08_advanced/backtest_traceability.md | Spec | Active |  |
| DOC-ROOT-125 | research/platform/governance/08_advanced/calendar_alignment.md | Spec | Active |  |
| DOC-ROOT-126 | research/platform/governance/08_advanced/calendars.md | Spec | Active |  |
| DOC-ROOT-127 | research/platform/governance/08_advanced/event_orchestration.md | Spec | Active |  |
| DOC-ROOT-128 | research/platform/governance/08_advanced/feature_service.md | Spec | Active |  |
| DOC-ROOT-129 | research/platform/governance/08_advanced/market_structure.md | Spec | Active |  |
| DOC-ROOT-136 | research/platform/governance/09_observability/README.md | Index | Active |  |
| DOC-ROOT-131 | research/platform/governance/09_observability/anomaly_self_healing.md | Spec | Active |  |
| DOC-ROOT-132 | research/platform/governance/09_observability/caching_nearline.md | Spec | Active |  |
| DOC-ROOT-133 | research/platform/governance/09_observability/chaos_drills.md | Spec | Active |  |
| DOC-ROOT-134 | research/platform/governance/09_observability/data_map_sync.md | Spec | Active |  |
| DOC-ROOT-135 | research/platform/governance/09_observability/feature_model_monitoring.md | Spec | Active |  |
| DOC-ROOT-137 | research/platform/governance/09_observability/schema_registry.md | Spec | Active |  |
| DOC-ROOT-138 | research/platform/governance/09_observability/security_baseline.md | Spec | Active |  |
| DOC-ROOT-139 | research/platform/governance/09_observability/sla_metrics.md | Spec | Active |  |
| DOC-ROOT-140 | research/platform/governance/09_observability/tenant_onboarding.md | Spec | Active |  |
| DOC-ROOT-149 | research/platform/governance/10_advanced/README.md | Index | Active |  |
| DOC-ROOT-141 | research/platform/governance/10_advanced/change_freeze.md | Spec | Active |  |
| DOC-ROOT-142 | research/platform/governance/10_advanced/contract_tests.md | Spec | Active |  |
| DOC-ROOT-143 | research/platform/governance/10_advanced/cross_region_strategy.md | Spec | Active |  |
| DOC-ROOT-144 | research/platform/governance/10_advanced/dependency_drills.md | Spec | Active |  |
| DOC-ROOT-145 | research/platform/governance/10_advanced/incident_response.md | Spec | Active |  |
| DOC-ROOT-146 | research/platform/governance/10_advanced/key_lifecycle.md | Spec | Active |  |
| DOC-ROOT-147 | research/platform/governance/10_advanced/platform_value.md | Spec | Active |  |
| DOC-ROOT-148 | research/platform/governance/10_advanced/portal_self_service.md | Spec | Active |  |
| DOC-ROOT-150 | research/platform/governance/10_advanced/retention_legal_hold.md | Spec | Active |  |
| DOC-ROOT-151 | research/platform/governance/10_advanced/retirement.md | Spec | Active |  |
| DOC-ROOT-152 | research/platform/governance/10_advanced/retirement_notice_windows.md | Spec | Active |  |
| DOC-ROOT-156 | research/platform/governance/11_cost/README.md | Index | Active |  |
| DOC-ROOT-153 | research/platform/governance/11_cost/anomaly_alerts.md | Spec | Active |  |
| DOC-ROOT-154 | research/platform/governance/11_cost/canary_dual_write.md | Spec | Active |  |
| DOC-ROOT-155 | research/platform/governance/11_cost/change_announcements.md | Spec | Active |  |
| DOC-ROOT-157 | research/platform/governance/11_cost/requirements_backlog.md | Spec | Active |  |
| DOC-ROOT-158 | research/platform/governance/11_cost/tier_rules.md | Spec | Active |  |
| DOC-ROOT-159 | research/platform/governance/11_cost/workload_classification.md | Spec | Active |  |
| DOC-ROOT-165 | research/platform/governance/12_audit/README.md | Index | Active |  |
| DOC-ROOT-160 | research/platform/governance/12_audit/accountability_access.md | Spec | Active |  |
| DOC-ROOT-161 | research/platform/governance/12_audit/api_compat_retention.md | Spec | Active |  |
| DOC-ROOT-162 | research/platform/governance/12_audit/data_map_export.md | Spec | Active |  |
| DOC-ROOT-163 | research/platform/governance/12_audit/error_budget_lineage.md | Spec | Active |  |
| DOC-ROOT-164 | research/platform/governance/12_audit/masking_sampling.md | Spec | Active |  |
| DOC-ROOT-170 | research/platform/governance/13_delivery/README.md | Index | Active |  |
| DOC-ROOT-166 | research/platform/governance/13_delivery/deliverables_closeout.md | Spec | Active |  |
| DOC-ROOT-167 | research/platform/governance/13_delivery/metrics_risks_cadence.md | Spec | Active |  |
| DOC-ROOT-168 | research/platform/governance/13_delivery/operations_handover.md | Spec | Active |  |
| DOC-ROOT-169 | research/platform/governance/13_delivery/pilot_launch.md | Spec | Active |  |
| DOC-ROOT-171 | research/platform/governance/13_delivery/training_enablement.md | Spec | Active |  |
| DOC-ROOT-173 | research/platform/governance/90_references/README.md | Index | Active |  |
| DOC-ROOT-172 | research/platform/governance/90_references/glossary.md | Spec | Active |  |
| DOC-ROOT-175 | research/platform/governance/README.md | Index | Active |  |
| DOC-ROOT-174 | research/platform/governance/executive_summary.md | Spec | Active |  |
| DOC-ROOT-178 | research/us-equity-stat-arb/US_EQUITY_STAT_ARB_EXECUTION_PLAN_CN.md | Spec | Active |  |
| DOC-ROOT-179 | research/us-equity-stat-arb/US_EQUITY_STAT_ARB_MASTER_DOC_CN.md | Spec | Active |  |
| DOC-ROOT-180 | research/us-equity-stat-arb/US_EQUITY_STAT_ARB_PLANNING_BRIEF_CN.md | Spec | Active |  |
| DOC-ROOT-181 | research/us-equity-stat-arb/US_EQUITY_STAT_ARB_REPORT_CN.md | Spec | Active |  |
| DOC-ROOT-177 | research/us-equity-stat-arb/data-subproject/US_EQUITY_STAT_ARB_DATA_SUBPROJECT_CN.md | Spec | Active |  |
| DOC-ROOT-186 | research/vendors/dolphindb/01_fit_assessment/README.md | Index | Active |  |
| DOC-ROOT-182 | research/vendors/dolphindb/01_fit_assessment/assessment.md | Spec | Active |  |
| DOC-ROOT-183 | research/vendors/dolphindb/01_fit_assessment/capabilities.md | Spec | Active |  |
| DOC-ROOT-184 | research/vendors/dolphindb/01_fit_assessment/compatibility_risks.md | Spec | Active |  |
| DOC-ROOT-185 | research/vendors/dolphindb/01_fit_assessment/overview.md | Spec | Active |  |
| DOC-ROOT-187 | research/vendors/dolphindb/01_fit_assessment/release_highlights.md | Spec | Active |  |
| DOC-ROOT-188 | research/vendors/dolphindb/01_fit_assessment/sdk_plugins.md | Spec | Active |  |
| DOC-ROOT-189 | research/vendors/dolphindb/01_fit_assessment/streaming_batch.md | Spec | Active |  |
| DOC-ROOT-190 | research/vendors/dolphindb/01_fit_assessment/version_facts.md | Spec | Active |  |
| DOC-ROOT-199 | research/vendors/dolphindb/02_poc_planning/README.md | Index | Active |  |
| DOC-ROOT-191 | research/vendors/dolphindb/02_poc_planning/acceptance_metrics.md | Spec | Active |  |
| DOC-ROOT-192 | research/vendors/dolphindb/02_poc_planning/batch_stream_script.md | Spec | Active |  |
| DOC-ROOT-193 | research/vendors/dolphindb/02_poc_planning/evidence_pack.md | Spec | Active |  |
| DOC-ROOT-194 | research/vendors/dolphindb/02_poc_planning/execution_cadence.md | Spec | Active |  |
| DOC-ROOT-195 | research/vendors/dolphindb/02_poc_planning/forward_plan.md | Spec | Active |  |
| DOC-ROOT-196 | research/vendors/dolphindb/02_poc_planning/l1_checklist.md | Spec | Active |  |
| DOC-ROOT-197 | research/vendors/dolphindb/02_poc_planning/learning_path.md | Spec | Active |  |
| DOC-ROOT-198 | research/vendors/dolphindb/02_poc_planning/load_test_script.md | Spec | Active |  |
| DOC-ROOT-200 | research/vendors/dolphindb/02_poc_planning/source_onboarding.md | Spec | Active |  |
| DOC-ROOT-201 | research/vendors/dolphindb/02_poc_planning/strategy_batch_stream.md | Spec | Active |  |
| DOC-ROOT-202 | research/vendors/dolphindb/02_poc_planning/strategy_ecosystem.md | Spec | Active |  |
| DOC-ROOT-203 | research/vendors/dolphindb/02_poc_planning/strategy_engine.md | Spec | Active |  |
| DOC-ROOT-204 | research/vendors/dolphindb/02_poc_planning/strategy_modeling.md | Spec | Active |  |
| DOC-ROOT-205 | research/vendors/dolphindb/02_poc_planning/strategy_pipeline.md | Spec | Active |  |
| DOC-ROOT-206 | research/vendors/dolphindb/02_poc_planning/strategy_roadmap.md | Spec | Active |  |
| DOC-ROOT-207 | research/vendors/dolphindb/02_poc_planning/templates_ddl.md | Spec | Active |  |
| DOC-ROOT-208 | research/vendors/dolphindb/02_poc_planning/test_matrix.md | Spec | Active |  |
| DOC-ROOT-209 | research/vendors/dolphindb/02_poc_planning/validation_plan.md | Spec | Active |  |
| DOC-ROOT-216 | research/vendors/dolphindb/03_integration/README.md | Index | Active |  |
| DOC-ROOT-210 | research/vendors/dolphindb/03_integration/architecture.md | Spec | Active |  |
| DOC-ROOT-211 | research/vendors/dolphindb/03_integration/data_models.md | Spec | Active |  |
| DOC-ROOT-212 | research/vendors/dolphindb/03_integration/decision_matrices.md | Spec | Active |  |
| DOC-ROOT-213 | research/vendors/dolphindb/03_integration/ecosystem.md | Spec | Active |  |
| DOC-ROOT-214 | research/vendors/dolphindb/03_integration/integration_map.md | Spec | Active |  |
| DOC-ROOT-215 | research/vendors/dolphindb/03_integration/performance_security.md | Spec | Active |  |
| DOC-ROOT-217 | research/vendors/dolphindb/03_integration/roadmap_acceptance.md | Spec | Active |  |
| DOC-ROOT-218 | research/vendors/dolphindb/03_integration/streaming_patterns.md | Spec | Active |  |
| DOC-ROOT-226 | research/vendors/dolphindb/04_phase_execution/README.md | Index | Active |  |
| DOC-ROOT-219 | research/vendors/dolphindb/04_phase_execution/phase0_assess.md | Spec | Active |  |
| DOC-ROOT-220 | research/vendors/dolphindb/04_phase_execution/phase1_evidence.md | Spec | Active |  |
| DOC-ROOT-221 | research/vendors/dolphindb/04_phase_execution/phase1_execution.md | Spec | Active |  |
| DOC-ROOT-222 | research/vendors/dolphindb/04_phase_execution/phase1_poc.md | Spec | Active |  |
| DOC-ROOT-223 | research/vendors/dolphindb/04_phase_execution/phase2_pilot.md | Spec | Active |  |
| DOC-ROOT-224 | research/vendors/dolphindb/04_phase_execution/phase3_scale.md | Spec | Active |  |
| DOC-ROOT-225 | research/vendors/dolphindb/04_phase_execution/phase4_optimize.md | Spec | Active |  |
| DOC-ROOT-227 | research/vendors/dolphindb/04_phase_execution/roadmap.md | Spec | Active |  |
| DOC-ROOT-237 | research/vendors/dolphindb/05_technical/README.md | Index | Active |  |
| DOC-ROOT-228 | research/vendors/dolphindb/05_technical/acceptance_optimizations.md | Spec | Active |  |
| DOC-ROOT-229 | research/vendors/dolphindb/05_technical/baseline_load_test.md | Spec | Active |  |
| DOC-ROOT-230 | research/vendors/dolphindb/05_technical/canary_rollback.md | Spec | Active |  |
| DOC-ROOT-231 | research/vendors/dolphindb/05_technical/capacity_baselines.md | Spec | Active |  |
| DOC-ROOT-232 | research/vendors/dolphindb/05_technical/consistency_quality.md | Spec | Active |  |
| DOC-ROOT-233 | research/vendors/dolphindb/05_technical/execution_checklist.md | Spec | Active |  |
| DOC-ROOT-234 | research/vendors/dolphindb/05_technical/lifecycle_tiers.md | Spec | Active |  |
| DOC-ROOT-235 | research/vendors/dolphindb/05_technical/observability_alerting.md | Spec | Active |  |
| DOC-ROOT-236 | research/vendors/dolphindb/05_technical/org_raci.md | Spec | Active |  |
| DOC-ROOT-238 | research/vendors/dolphindb/05_technical/reference_blueprint.md | Spec | Active |  |
| DOC-ROOT-239 | research/vendors/dolphindb/05_technical/reliability_recovery.md | Spec | Active |  |
| DOC-ROOT-240 | research/vendors/dolphindb/05_technical/risk_migration.md | Spec | Active |  |
| DOC-ROOT-241 | research/vendors/dolphindb/05_technical/risks_capacity.md | Spec | Active |  |
| DOC-ROOT-242 | research/vendors/dolphindb/05_technical/schema_script_standards.md | Spec | Active |  |
| DOC-ROOT-243 | research/vendors/dolphindb/05_technical/security_access.md | Spec | Active |  |
| DOC-ROOT-244 | research/vendors/dolphindb/05_technical/tactical_plan.md | Spec | Active |  |
| DOC-ROOT-245 | research/vendors/dolphindb/05_technical/validation_matrix.md | Spec | Active |  |
| DOC-ROOT-252 | research/vendors/dolphindb/06_templates/README.md | Index | Active |  |
| DOC-ROOT-246 | research/vendors/dolphindb/06_templates/ddl_cash_corp_actions.md | Spec | Active |  |
| DOC-ROOT-247 | research/vendors/dolphindb/06_templates/ddl_risk_nav.md | Spec | Active |  |
| DOC-ROOT-248 | research/vendors/dolphindb/06_templates/ddl_signals.md | Spec | Active |  |
| DOC-ROOT-249 | research/vendors/dolphindb/06_templates/load_test_skeleton.md | Spec | Active |  |
| DOC-ROOT-250 | research/vendors/dolphindb/06_templates/pipeline_skeleton.md | Spec | Active |  |
| DOC-ROOT-251 | research/vendors/dolphindb/06_templates/query_templates.md | Spec | Active |  |
| DOC-ROOT-253 | research/vendors/dolphindb/06_templates/stream_engine_examples.md | Spec | Active |  |
| DOC-ROOT-254 | research/vendors/dolphindb/06_templates/streaming_ddl_core.md | Spec | Active |  |
| DOC-ROOT-255 | research/vendors/dolphindb/06_templates/streaming_quality.md | Spec | Active |  |
| DOC-ROOT-256 | research/vendors/dolphindb/06_templates/streaming_sql_cep.md | Spec | Active |  |
| DOC-ROOT-261 | research/vendors/dolphindb/07_optimization/README.md | Index | Active |  |
| DOC-ROOT-257 | research/vendors/dolphindb/07_optimization/patch_backfill.md | Spec | Active |  |
| DOC-ROOT-258 | research/vendors/dolphindb/07_optimization/performance_tuning.md | Spec | Active |  |
| DOC-ROOT-259 | research/vendors/dolphindb/07_optimization/pit_cdc.md | Spec | Active |  |
| DOC-ROOT-260 | research/vendors/dolphindb/07_optimization/query_optimization.md | Spec | Active |  |
| DOC-ROOT-262 | research/vendors/dolphindb/07_optimization/subscription_fault_tolerance.md | Spec | Active |  |
| DOC-ROOT-267 | research/vendors/dolphindb/08_operations/README.md | Index | Active |  |
| DOC-ROOT-263 | research/vendors/dolphindb/08_operations/delivery_flow.md | Spec | Active |  |
| DOC-ROOT-264 | research/vendors/dolphindb/08_operations/ingest_standardization.md | Spec | Active |  |
| DOC-ROOT-265 | research/vendors/dolphindb/08_operations/metadata_isolation.md | Spec | Active |  |
| DOC-ROOT-266 | research/vendors/dolphindb/08_operations/productization_service.md | Spec | Active |  |
| DOC-ROOT-268 | research/vendors/dolphindb/08_operations/release_management.md | Spec | Active |  |
| DOC-ROOT-269 | research/vendors/dolphindb/08_operations/runbook.md | Spec | Active |  |
| DOC-ROOT-270 | research/vendors/dolphindb/08_operations/schema_evolution.md | Spec | Active |  |
| DOC-ROOT-271 | research/vendors/dolphindb/08_operations/sli_slo.md | Spec | Active |  |
| DOC-ROOT-276 | research/vendors/dolphindb/09_services/README.md | Index | Active |  |
| DOC-ROOT-272 | research/vendors/dolphindb/09_services/audit_isolation.md | Spec | Active |  |
| DOC-ROOT-273 | research/vendors/dolphindb/09_services/contracts_versioning.md | Spec | Active |  |
| DOC-ROOT-274 | research/vendors/dolphindb/09_services/people_improvement.md | Spec | Active |  |
| DOC-ROOT-275 | research/vendors/dolphindb/09_services/quality_dictionary.md | Spec | Active |  |
| DOC-ROOT-277 | research/vendors/dolphindb/09_services/service_interfaces.md | Spec | Active |  |
| DOC-ROOT-278 | research/vendors/dolphindb/09_services/serving_views.md | Spec | Active |  |
| DOC-ROOT-279 | research/vendors/dolphindb/09_services/testing_gates.md | Spec | Active |  |
| DOC-ROOT-287 | research/vendors/dolphindb/10_monitoring/README.md | Index | Active |  |
| DOC-ROOT-280 | research/vendors/dolphindb/10_monitoring/capacity_estimation.md | Spec | Active |  |
| DOC-ROOT-281 | research/vendors/dolphindb/10_monitoring/dashboard.md | Spec | Active |  |
| DOC-ROOT-282 | research/vendors/dolphindb/10_monitoring/domain_dictionary.md | Spec | Active |  |
| DOC-ROOT-283 | research/vendors/dolphindb/10_monitoring/interface_contracts.md | Spec | Active |  |
| DOC-ROOT-284 | research/vendors/dolphindb/10_monitoring/multi_cluster_collab.md | Spec | Active |  |
| DOC-ROOT-285 | research/vendors/dolphindb/10_monitoring/ops_scripts.md | Spec | Active |  |
| DOC-ROOT-286 | research/vendors/dolphindb/10_monitoring/partition_tuning.md | Spec | Active |  |
| DOC-ROOT-288 | research/vendors/dolphindb/10_monitoring/regression_scenarios.md | Spec | Active |  |
| DOC-ROOT-289 | research/vendors/dolphindb/10_monitoring/release_mechanism.md | Spec | Active |  |
| DOC-ROOT-290 | research/vendors/dolphindb/10_monitoring/resource_governance.md | Spec | Active |  |
| DOC-ROOT-296 | research/vendors/dolphindb/11_integration/README.md | Index | Active |  |
| DOC-ROOT-291 | research/vendors/dolphindb/11_integration/alignment_di_effect.md | Spec | Active |  |
| DOC-ROOT-292 | research/vendors/dolphindb/11_integration/catalog_security.md | Spec | Active |  |
| DOC-ROOT-293 | research/vendors/dolphindb/11_integration/end_to_end_path.md | Spec | Active |  |
| DOC-ROOT-294 | research/vendors/dolphindb/11_integration/ops_checklists.md | Spec | Active |  |
| DOC-ROOT-295 | research/vendors/dolphindb/11_integration/promotion_checklist.md | Spec | Active |  |
| DOC-ROOT-303 | research/vendors/dolphindb/12_scale/README.md | Index | Active |  |
| DOC-ROOT-297 | research/vendors/dolphindb/12_scale/assumptions.md | Spec | Active |  |
| DOC-ROOT-298 | research/vendors/dolphindb/12_scale/cost_ops_governance.md | Spec | Active |  |
| DOC-ROOT-299 | research/vendors/dolphindb/12_scale/environment_release.md | Spec | Active |  |
| DOC-ROOT-300 | research/vendors/dolphindb/12_scale/index_late_data.md | Spec | Active |  |
| DOC-ROOT-301 | research/vendors/dolphindb/12_scale/multi_asset_models.md | Spec | Active |  |
| DOC-ROOT-302 | research/vendors/dolphindb/12_scale/multi_market_dr.md | Spec | Active |  |
| DOC-ROOT-304 | research/vendors/dolphindb/12_scale/scale_out_strategy.md | Spec | Active |  |
| DOC-ROOT-305 | research/vendors/dolphindb/12_scale/sla_budget_gates.md | Spec | Active |  |
| DOC-ROOT-309 | research/vendors/dolphindb/13_export/README.md | Index | Active |  |
| DOC-ROOT-306 | research/vendors/dolphindb/13_export/downstream_consumption.md | Spec | Active |  |
| DOC-ROOT-307 | research/vendors/dolphindb/13_export/exchange_formats.md | Spec | Active |  |
| DOC-ROOT-308 | research/vendors/dolphindb/13_export/governance_templates_note.md | Spec | Active |  |
| DOC-ROOT-310 | research/vendors/dolphindb/13_export/training_data.md | Spec | Active |  |
| DOC-ROOT-315 | research/vendors/dolphindb/14_diagnostics/README.md | Index | Active |  |
| DOC-ROOT-311 | research/vendors/dolphindb/14_diagnostics/capacity.md | Spec | Active |  |
| DOC-ROOT-312 | research/vendors/dolphindb/14_diagnostics/import_throughput.md | Spec | Active |  |
| DOC-ROOT-313 | research/vendors/dolphindb/14_diagnostics/multi_model_mapping.md | Spec | Active |  |
| DOC-ROOT-314 | research/vendors/dolphindb/14_diagnostics/perf_profiling.md | Spec | Active |  |
| DOC-ROOT-316 | research/vendors/dolphindb/14_diagnostics/script_versioning.md | Spec | Active |  |
| DOC-ROOT-317 | research/vendors/dolphindb/14_diagnostics/streaming_cep.md | Spec | Active |  |
| DOC-ROOT-323 | research/vendors/dolphindb/90_references/README.md | Index | Active |  |
| DOC-ROOT-318 | research/vendors/dolphindb/90_references/conclusion.md | Spec | Active |  |
| DOC-ROOT-319 | research/vendors/dolphindb/90_references/config_baselines.md | Spec | Active |  |
| DOC-ROOT-320 | research/vendors/dolphindb/90_references/glossary.md | Spec | Active |  |
| DOC-ROOT-321 | research/vendors/dolphindb/90_references/pitfalls.md | Spec | Active |  |
| DOC-ROOT-322 | research/vendors/dolphindb/90_references/query_isolation.md | Spec | Active |  |
| DOC-ROOT-324 | research/vendors/dolphindb/90_references/ssot_promotion.md | Spec | Active |  |
| DOC-ROOT-326 | research/vendors/dolphindb/README.md | Index | Active |  |
| DOC-ROOT-325 | research/vendors/dolphindb/executive_summary.md | Spec | Active |  |

### Architecture Decisions

| Doc ID | Path | Role | Status | Notes |
| ------ | ---- | ---- | ------ | ----- |
| DOC-ADR-043 | adr/ADR_CODE_LINKS.md | Reference | Active | ADR/code bidirectional link registry |
| DOC-ADR-039 | adr/ADR_DEPENDENCY_MAP.md | ADR | Active |  |
| DOC-ADR-040 | adr/ADR_INDEX.md | ADR | Active |  |
| DOC-ADR-042 | adr/README.md | Index | Active |  |
| DOC-ADR-019 | adr/archives/ADR-019-VISUALIZATION.md | ADR | Superseded |  |
| DOC-ADR-001 | adr/current/ADR-001-IMMUTABILITY.md | ADR | Accepted |  |
| DOC-ADR-120 | adr/current/ADR-001-IMMUTABILITY/APPENDIX.md | Appendix | Active |  |
| DOC-ADR-002 | adr/current/ADR-002-EFFECT_FIVE_LAYER.md | ADR | Accepted |  |
| DOC-ADR-003 | adr/current/ADR-003-EFFECT_STANDARDIZATION.md | ADR | Accepted |  |
| DOC-ADR-004 | adr/current/ADR-004-DI_RUN_RETURN.md | ADR | Accepted |  |
| DOC-ADR-005 | adr/current/ADR-005-SCOPE_ABSTRACTION.md | ADR | Accepted |  |
| DOC-ADR-006 | adr/current/ADR-006-CONSTRUCTOR_INJECTION.md | ADR | Accepted |  |
| DOC-ADR-007 | adr/current/ADR-007-EXCEPTIONS_IMPLEMENTATION.md | ADR | Accepted |  |
| DOC-ADR-008 | adr/current/ADR-008-BACKPORTS_INTEGRATION.md | ADR | Accepted |  |
| DOC-ADR-009 | adr/current/ADR-009-TYPE_VARIABLE_MANAGEMENT.md | ADR | Accepted |  |
| DOC-ADR-010 | adr/current/ADR-010-ASYNC_PROCESSING.md | ADR | Accepted |  |
| DOC-ADR-011 | adr/current/ADR-011-OBSERVABILITY_STRATEGY.md | ADR | Accepted |  |
| DOC-ADR-012 | adr/current/ADR-012-THREAD_SAFETY.md | ADR | Accepted |  |
| DOC-ADR-013 | adr/current/ADR-013-PROGRESSIVE_COMPILATION.md | ADR | Accepted |  |
| DOC-ADR-014 | adr/current/ADR-014-PARALLEL_RESOLUTION.md | ADR | Accepted |  |
| DOC-ADR-015 | adr/current/ADR-015-OPENTELEMETRY.md | ADR | Accepted |  |
| DOC-ADR-016 | adr/current/ADR-016-GLOBAL_CACHE.md | ADR | Accepted |  |
| DOC-ADR-017 | adr/current/ADR-017-HKT_SIMULATION.md | ADR | Accepted |  |
| DOC-ADR-018 | adr/current/ADR-018-GRAPH_PERSISTENCE.md | ADR | Accepted |  |
| DOC-ADR-020 | adr/current/ADR-020-ENTERPRISE_ARCHITECTURE.md | ADR | Accepted |  |
| DOC-ADR-021 | adr/current/ADR-021-CONFIG_DSL_SYNTAX_SUGAR.md | ADR | Accepted |  |
| DOC-ADR-022 | adr/current/ADR-022-OPERATOR_OVERLOADING.md | ADR | Accepted |  |
| DOC-ADR-023 | adr/current/ADR-023-RESULT_TYPE_DEFINITION.md | ADR | Accepted |  |
| DOC-ADR-024 | adr/current/ADR-024-RESULT_EXTENSIONS.md | ADR | Accepted |  |
| DOC-ADR-025 | adr/current/ADR-025-OPTIONAL-DEPENDENCIES.md | ADR | Accepted |  |
| DOC-ADR-026 | adr/current/ADR-026-SERIALIZATION_STRATEGY.md | ADR | Accepted |  |
| DOC-ADR-027 | adr/current/ADR-027-HOOK_CONTRACTS.md | ADR | Accepted |  |
| DOC-ADR-028 | adr/current/ADR-028-ERROR_CHANNEL_POLICY.md | ADR | Accepted |  |
| DOC-ADR-029 | adr/current/ADR-029-MAPBACKEND_STRATEGY.md | ADR | Accepted |  |
| DOC-ADR-121 | adr/current/ADR-029-MAPBACKEND_STRATEGY/APPENDIX.md | Appendix | Active |  |
| DOC-ADR-030 | adr/current/ADR-030-DEPENDENCY_KEY_POLICY.md | ADR | Accepted |  |
| DOC-ADR-031 | adr/current/ADR-031-FIELD_CAPABILITY_ABSORPTION.md | ADR | Accepted |  |
| DOC-ADR-032 | adr/current/ADR-032-COMPATIBILITY_BASE_BOUNDARY.md | ADR | Accepted |  |
| DOC-ADR-033 | adr/current/ADR-033-DEPENDENCY_CYCLE_POLICY.md | ADR | Accepted |  |
| DOC-ADR-034 | adr/current/ADR-034-PIPELINE_DSL_SPECIFICATION.md | ADR | Accepted |  |
| DOC-ADR-035 | adr/current/ADR-035-ORCHESTRATION_ADAPTER_CONTRACT.md | ADR | Accepted |  |
| DOC-ADR-036 | adr/current/ADR-036-RESOURCE_LIMITS_PLACEMENT.md | ADR | Accepted |  |
| DOC-ADR-037 | adr/current/ADR-037-IR_FOUNDATION_AND_AUDIT_ENVELOPE.md | ADR | Accepted |  |
| DOC-ADR-038 | adr/reports/ADR_AUDIT_REPORT.md | ADR | Active |  |
| DOC-ADR-085 | adr/reports/ADR_AUDIT_REPORT/01_EXECUTIVE_INTENT.md | Appendix | Active |  |
| DOC-ADR-086 | adr/reports/ADR_AUDIT_REPORT/02_FIRST_PRINCIPLES_FRAME.md | Appendix | Active |  |
| DOC-ADR-087 | adr/reports/ADR_AUDIT_REPORT/03_HARD_CONSTRAINTS_AND_OPTIMIZATION_OBJECTIVES.md | Appendix | Active |  |
| DOC-ADR-088 | adr/reports/ADR_AUDIT_REPORT/04_DECISION_PRECEDENCE.md | Appendix | Active |  |
| DOC-ADR-089 | adr/reports/ADR_AUDIT_REPORT/05_OPTIMIZATION_MODEL.md | Appendix | Active |  |
| DOC-ADR-090 | adr/reports/ADR_AUDIT_REPORT/06_NON_GOALS.md | Appendix | Active |  |
| DOC-ADR-091 | adr/reports/ADR_AUDIT_REPORT/07_SCOPE_AND_INPUTS.md | Appendix | Active |  |
| DOC-ADR-092 | adr/reports/ADR_AUDIT_REPORT/08_METHOD_OVERVIEW.md | Appendix | Active |  |
| DOC-ADR-093 | adr/reports/ADR_AUDIT_REPORT/09_ANALYSIS_TRACE_EVIDENCE_WALKTHROUGH.md | Appendix | Active |  |
| DOC-ADR-094 | adr/reports/ADR_AUDIT_REPORT/10_ARCHIVE_ADR_DELTA_ANALYSIS_HISTORICAL_INPUTS.md | Appendix | Active |  |
| DOC-ADR-095 | adr/reports/ADR_AUDIT_REPORT/11_CORE_INVARIANTS_NON_NEGOTIABLES.md | Appendix | Active |  |
| DOC-ADR-096 | adr/reports/ADR_AUDIT_REPORT/12_MECE_AXES.md | Appendix | Active |  |
| DOC-ADR-097 | adr/reports/ADR_AUDIT_REPORT/13_MECE_AND_OVERLAP_DIAGNOSTICS.md | Appendix | Active |  |
| DOC-ADR-098 | adr/reports/ADR_AUDIT_REPORT/14_MERGE_SPLIT_AND_NEW_ADR_ASSESSMENT.md | Appendix | Active |  |
| DOC-ADR-099 | adr/reports/ADR_AUDIT_REPORT/15_PROOF_OBLIGATIONS_AND_QUALITY_GATES.md | Appendix | Active |  |
| DOC-ADR-100 | adr/reports/ADR_AUDIT_REPORT/16_CI_VERIFICATION_MATRIX.md | Appendix | Active |  |
| DOC-ADR-101 | adr/reports/ADR_AUDIT_REPORT/17_GAP_REGISTER.md | Appendix | Active |  |
| DOC-ADR-102 | adr/reports/ADR_AUDIT_REPORT/18_SSOT_DRIFT_SCAN_CORE_GUIDES.md | Appendix | Active |  |
| DOC-ADR-103 | adr/reports/ADR_AUDIT_REPORT/19_DESIGN_CORRECTIONS.md | Appendix | Active |  |
| DOC-ADR-104 | adr/reports/ADR_AUDIT_REPORT/20_FIELD_METAPHOR_AUDIT.md | Appendix | Active |  |
| DOC-ADR-105 | adr/reports/ADR_AUDIT_REPORT/21_TARGET_END_STATE_FINAL_DESIGN.md | Appendix | Active |  |
| DOC-ADR-106 | adr/reports/ADR_AUDIT_REPORT/22_PIPELINE_DSL_AND_ORCHESTRATION_ALIGNMENT_EXTENSION_ONLY.md | Appendix | Active |  |
| DOC-ADR-107 | adr/reports/ADR_AUDIT_REPORT/23_INTEGRATION_ARCHITECTURE_PATTERN_SET.md | Appendix | Active |  |
| DOC-ADR-108 | adr/reports/ADR_AUDIT_REPORT/24_ADAPTER_TEMPLATE_CANONICAL.md | Appendix | Active |  |
| DOC-ADR-109 | adr/reports/ADR_AUDIT_REPORT/25_MINIMAL_APP_WORKFLOW_AND_ANTI_PATTERNS.md | Appendix | Active |  |
| DOC-ADR-110 | adr/reports/ADR_AUDIT_REPORT/26_CONSTRAINT_TO_ADR_TRACEABILITY_MATRIX.md | Appendix | Active |  |
| DOC-ADR-111 | adr/reports/ADR_AUDIT_REPORT/27_OPTIMIZATION_MAPPING_BEFORE_TO_AFTER.md | Appendix | Active |  |
| DOC-ADR-112 | adr/reports/ADR_AUDIT_REPORT/28_POST_029_ADRS_CURRENT.md | Appendix | Active |  |
| DOC-ADR-113 | adr/reports/ADR_AUDIT_REPORT/29_FINAL_ADR_SHAPE_CURRENT.md | Appendix | Active |  |
| DOC-ADR-114 | adr/reports/ADR_AUDIT_REPORT/30_ADR_ORDERING_PLAN.md | Appendix | Active |  |
| DOC-ADR-115 | adr/reports/ADR_AUDIT_REPORT/31_FUTURE_ADR_EXTENSION_GUIDE.md | Appendix | Active |  |
| DOC-ADR-116 | adr/reports/ADR_AUDIT_REPORT/32_NEXT_STEP_PLAN_SUSTAINMENT_AND_EXPANSION.md | Appendix | Active |  |
| DOC-ADR-117 | adr/reports/ADR_AUDIT_REPORT/33_CONCLUSION.md | Appendix | Active |  |
| DOC-ADR-118 | adr/reports/ADR_AUDIT_REPORT/34_ACCEPTANCE_SUMMARY.md | Appendix | Active |  |
| DOC-ADR-119 | adr/reports/ADR_AUDIT_REPORT/35_EXECUTION_STATUS.md | Appendix | Active |  |
| DOC-ADR-041 | adr/templates/ADR_TEMPLATE.md | Template | Draft |  |

### Guides

| Doc ID | Path | Role | Status | Notes |
| ------ | ---- | ---- | ------ | ----- |
| DOC-GUIDE-011 | guides/README.md | Index | Active |  |
| DOC-GUIDE-004 | guides/design/01_DESIGN_STYLE_GUIDE.md | Guide | Active |  |
| DOC-GUIDE-008 | guides/design/02_GUIDE_ORGANIZATION.md | Guide | Active |  |
| DOC-GUIDE-013 | guides/design/README.md | Index | Active |  |
| DOC-GUIDE-001 | guides/fp/01_MONAD_DECISION.md | Guide | Active |  |
| DOC-GUIDE-015 | guides/fp/README.md | Index | Active |  |
| DOC-GUIDE-002 | guides/perf/01_BENCHMARKS.md | Guide | Active |  |
| DOC-GUIDE-024 | guides/perf/02_RESOURCE_LIMITS_TUNING.md | Guide | Active |  |
| DOC-GUIDE-025 | guides/perf/03_METRICS_AGGREGATION.md | Guide | Active |  |
| DOC-GUIDE-026 | guides/perf/04_CI_INTEGRATION.md | Guide | Active |  |
| DOC-GUIDE-027 | guides/perf/05_MONITORING_INTEGRATION.md | Guide | Active |  |
| DOC-GUIDE-028 | guides/perf/06_TROUBLESHOOTING.md | Guide | Active |  |
| DOC-GUIDE-049 | guides/perf/07_DASHBOARD_TEMPLATES.md | Guide | Active |  |
| DOC-GUIDE-016 | guides/perf/README.md | Index | Active |  |
| DOC-GUIDE-010 | guides/reference/01_QUICK_REFERENCE.md | Guide | Active |  |
| DOC-GUIDE-005 | guides/reference/02_DEVELOPER_CHEATSHEET.md | Guide | Active |  |
| DOC-GUIDE-007 | guides/reference/03_GLOSSARY.md | Guide | Active |  |
| DOC-GUIDE-017 | guides/reference/04_TESTING_STRATEGY.md | Guide | Active |  |
| DOC-GUIDE-018 | guides/reference/05_RUNBOOK_REGISTRY.md | Guide | Active |  |
| DOC-GUIDE-019 | guides/reference/06_REPO_LAYOUT.md | Guide | Active |  |
| DOC-GUIDE-020 | guides/reference/07_PACKAGE_METADATA_POLICY.md | Guide | Active |  |
| DOC-GUIDE-021 | guides/reference/08_CLI_CONFIG_PRECEDENCE.md | Guide | Active |  |
| DOC-GUIDE-035 | guides/reference/08_CODE_QUALITY_REPORT.md | Audit | Active | Code quality & coverage analysis |
| DOC-GUIDE-022 | guides/reference/09_AUTONOMOUS_EXECUTION.md | Guide | Active |  |
| DOC-GUIDE-023 | guides/reference/10_IDE_TOOLING.md | Guide | Active |  |
| DOC-GUIDE-036 | guides/reference/11_DOCUMENTATION_STYLE_GUIDE.md | Guide | Active | Documentation style guide |
| DOC-GUIDE-037 | guides/reference/12_SPEC_WORKFLOW.md | Guide | Active | OpenSpec workflow |
| DOC-GUIDE-038 | guides/reference/13_FORMAT_SELECTION_GUIDE.md | Guide | Active | Format selection guide |
| DOC-GUIDE-169 | guides/reference/14_RESOURCE_URI_MIGRATION_NOTICE.md | Guide | Active | Resource URI migration notice |
| DOC-GUIDE-170 | guides/reference/15_LEGACY_CONTROL_PLANE_UNIFIED_BASELINE.md | Guide | Active | Legacy control-plane unified operating baseline |
| DOC-GUIDE-171 | guides/reference/16_AUTONOMY_FOUNDATION_ROLLOUT.md | Guide | Active | Autonomy foundation rollout execution guidance |
| DOC-GUIDE-172 | guides/reference/17_REPO_GOVERNANCE_OPERATING_MODEL.md | Guide | Active | First-principles governance operating model |
| DOC-GUIDE-177 | guides/reference/17_REPO_GOVERNANCE_OPERATING_MODEL_APPENDICES.md | Guide | Active | Companion appendices for governance inventory |
| DOC-GUIDE-179 | guides/reference/17_REPO_GOVERNANCE_OPERATING_MODEL_APPENDICES_ASSURANCE_AND_RULES.md | Guide | Active | Appendix part 2 (H-K) governance inventories |
| DOC-GUIDE-178 | guides/reference/17_REPO_GOVERNANCE_OPERATING_MODEL_APPENDICES_CORE_SURFACES.md | Guide | Active | Appendix part 1 (A-G) governance inventories |
| DOC-GUIDE-173 | guides/reference/18_REPO_GOVERNANCE_EXECUTIVE_BRIEF.md | Guide | Active | Decision-focused governance summary |
| DOC-GUIDE-175 | guides/reference/19_DOCKER_FIRST_RUNTIME_GOVERNANCE_ROADMAP.md | Guide | Active | Docker-first runtime governance roadmap |
| DOC-GUIDE-176 | guides/reference/20_TEMPORAL_MIGRATION_PLAYBOOK.md | Guide | Active | Temporal migration playbook |
| DOC-GUIDE-180 | guides/reference/21_DOCUMENTATION_OPERATING_MODEL.md | Guide | Active | Reusable documentation operating model |
| DOC-GUIDE-181 | guides/reference/22_DOCUMENTATION_SYSTEM_ADOPTION.md | Guide | Active | Repository-specific documentation adoption contract |
| DOC-GUIDE-182 | guides/reference/23_QUANT_PRIVATE_FUND_AGENT_OPERATING_MODEL.md | Spec | Active |  |
| DOC-GUIDE-012 | guides/reference/README.md | Index | Active |  |
| DOC-GUIDE-003 | guides/usage/01_CODE_EXAMPLES.md | Index | Active | Example registry (refactored, 44 Example IDs) |
| DOC-GUIDE-009 | guides/usage/02_MIGRATION_GUIDE.md | Guide | Active |  |
| DOC-GUIDE-006 | guides/usage/03_ENTERPRISE_POSITIONING.md | Guide | Active |  |
| DOC-GUIDE-029 | guides/usage/04_BASIC_USAGE.md | Guide | Active |  |
| DOC-GUIDE-030 | guides/usage/05_ADVANCED_FEATURES.md | Guide | Active |  |
| DOC-GUIDE-031 | guides/usage/06_OPTIMIZATION_ERROR.md | Guide | Active |  |
| DOC-GUIDE-032 | guides/usage/07_CONVENTIONS_TYPES.md | Guide | Active |  |
| DOC-GUIDE-033 | guides/usage/08_APPLICATION_PATTERNS.md | Guide | Active |  |
| DOC-GUIDE-014 | guides/usage/README.md | Index | Active |  |

### Data Platform

| Doc ID | Path | Role | Status | Notes |
| ------ | ---- | ---- | ------ | ----- |
| DOC-DATA-003 | guides/data-platform/01_DSL.md | Guide | Active |  |
| DOC-DATA-004 | guides/data-platform/02_METADATA_POLICY.md | Guide | Active |  |
| DOC-DATA-005 | guides/data-platform/03_ADAPTERS.md | Guide | Active |  |
| DOC-DATA-289 | guides/data-platform/04_CONNECTORS.md | Spec | Active |  |
| DOC-DATA-290 | guides/data-platform/05_PIT_CDC.md | Spec | Active |  |
| DOC-DATA-026 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY.md | Guide | Active |  |
| DOC-DATA-291 | guides/data-platform/07_OPERATIONS.md | Spec | Active |  |
| DOC-DATA-034 | guides/data-platform/08_BI_CONSUMPTION.md | Guide | Active |  |
| DOC-DATA-035 | guides/data-platform/09_STREAMING_REALTIME.md | Guide | Active |  |
| DOC-DATA-036 | guides/data-platform/10_FEATURE_STORE_ML.md | Guide | Active |  |
| DOC-DATA-037 | guides/data-platform/11_DATA_APIS_SHARING.md | Guide | Active |  |
| DOC-DATA-038 | guides/data-platform/12_INTEGRATION_RECOMMENDATIONS.md | Guide | Active |  |
| DOC-DATA-041 | guides/data-platform/13_SPEC_PLAN_RUNNER.md | Guide | Active |  |
| DOC-DATA-045 | guides/data-platform/14_DOMAIN_MODELING.md | Guide | Active |  |
| DOC-DATA-047 | guides/data-platform/15_REFERENCE_SERVICES.md | Guide | Active |  |
| DOC-DATA-048 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT.md | Guide | Active |  |
| DOC-DATA-051 | guides/data-platform/17_IR_EXECUTION_ARCHITECTURE.md | Guide | Active | IR execution architecture |
| DOC-DATA-039 | guides/data-platform/90_APPENDIX.md | Guide | Active |  |
| DOC-DATA-040 | guides/data-platform/README.md | Index | Active |  |

### Planning

| Doc ID | Path | Role | Status | Notes |
| ------ | ---- | ---- | ------ | ----- |
| DOC-PLAN-001 | planning/00/01_ECOSYSTEM_PLAN.md | Planning | Active |  |
| DOC-PLAN-008 | planning/00/01_ECOSYSTEM_PLAN/01_1_EXECUTIVE_SUMMARY.md | Planning | Active |  |
| DOC-PLAN-009 | planning/00/01_ECOSYSTEM_PLAN/02_2_GOALS.md | Planning | Active |  |
| DOC-PLAN-010 | planning/00/01_ECOSYSTEM_PLAN/03_3_NON_GOALS.md | Planning | Active |  |
| DOC-PLAN-011 | planning/00/01_ECOSYSTEM_PLAN/04_4_ALIGNMENT_WITH_FINAL_DESIGN_SSOT.md | Planning | Active |  |
| DOC-PLAN-012 | planning/00/01_ECOSYSTEM_PLAN/05_5_CORE_ARCHITECTURE_OVERVIEW.md | Planning | Active |  |
| DOC-PLAN-013 | planning/00/01_ECOSYSTEM_PLAN/06_6_CORE_SCOPE_DI_EFFECT_CORE.md | Planning | Active |  |
| DOC-PLAN-014 | planning/00/01_ECOSYSTEM_PLAN/07_7_CORE_DEPENDENCY_POLICY.md | Planning | Active |  |
| DOC-PLAN-015 | planning/00/01_ECOSYSTEM_PLAN/08_8_STDLIB_SCOPE_DI_EFFECT_STDLIB.md | Planning | Active |  |
| DOC-PLAN-016 | planning/00/01_ECOSYSTEM_PLAN/09_9_EXTENSION_PANORAMA_FULL_ECOSYSTEM.md | Planning | Active |  |
| DOC-PLAN-017 | planning/00/01_ECOSYSTEM_PLAN/10_OBSERVABILITY_PACKAGE_DETAIL.md | Planning | Active |  |
| DOC-PLAN-018 | planning/00/01_ECOSYSTEM_PLAN/11_TESTING_PACKAGE_DETAIL.md | Planning | Active |  |
| DOC-PLAN-019 | planning/00/01_ECOSYSTEM_PLAN/12_FUNCTIONAL_AND_DATA_PACKAGE_DETAIL.md | Planning | Active |  |
| DOC-PLAN-020 | planning/00/01_ECOSYSTEM_PLAN/13_MONOREPO_LAYOUT.md | Planning | Active |  |
| DOC-PLAN-021 | planning/00/01_ECOSYSTEM_PLAN/14_VERSIONING_AND_RELEASE.md | Planning | Active |  |
| DOC-PLAN-022 | planning/00/01_ECOSYSTEM_PLAN/15_MIGRATION_GUIDANCE.md | Planning | Active |  |
| DOC-PLAN-023 | planning/00/01_ECOSYSTEM_PLAN/16_RISK_REGISTER.md | Planning | Active |  |
| DOC-PLAN-024 | planning/00/01_ECOSYSTEM_PLAN/17_EXPERT_COMMITTEE_REVIEW_SUMMARY.md | Planning | Active |  |
| DOC-PLAN-025 | planning/00/01_ECOSYSTEM_PLAN/18_MULTI_AGENT_COORDINATION_ROADMAP.md | Planning | Active |  |
| DOC-PLAN-026 | planning/00/01_ECOSYSTEM_PLAN/19_OPEN_DECISIONS.md | Planning | Active |  |
| DOC-PLAN-027 | planning/00/01_ECOSYSTEM_PLAN/20_NEXT_ACTIONS.md | Planning | Active |  |
| DOC-PLAN-028 | planning/00/01_ECOSYSTEM_PLAN/21_EXECUTION_ROADMAP_STAGES_0_5.md | Planning | Active |  |
| DOC-PLAN-041 | planning/00/02_ARCHIVE/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md | Planning | Superseded | Final archived source for legacy planning/02/04 topic |
| DOC-PLAN-052 | planning/00/02_ARCHIVE/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md | Planning | Superseded | Final archived source for legacy planning/02/07 topic |
| DOC-PLAN-045 | planning/00/02_ARCHIVE/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md | Planning | Superseded | Final archived source for legacy planning/02/10 topic |
| DOC-PLAN-054 | planning/00/02_ARCHIVE/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md | Planning | Superseded | Final archived source for legacy planning/02/13 topic |
| DOC-PLAN-002 | planning/00/02_SSOT_ALIGNMENT_CHECKLIST.md | Planning | Active |  |
| DOC-PLAN-003 | planning/00/03_CLOSED_LOOP_CHECKLIST.md | Planning | Active |  |
| DOC-PLAN-004 | planning/00/04_FULL_PICTURE_PROGRESS.md | Planning | Active |  |
| DOC-PLAN-006 | planning/00/05_ECOSYSTEM_PLAN_APPENDIX.md | Appendix | Active | Ecosystem plan appendix |
| DOC-PLAN-007 | planning/01/01_IR_EXECUTION_PLAN.md | Planning | Active | IR execution plan |
| DOC-PLAN-029 | planning/01/01_IR_EXECUTION_PLAN/01_1_EXECUTIVE_SUMMARY_AND_GOALS.md | Planning | Active |  |
| DOC-PLAN-048 | planning/01/01_IR_EXECUTION_PLAN/02_2_STAGE_PLAN_MONTH_1.md | Planning | Active |  |
| DOC-PLAN-049 | planning/01/01_IR_EXECUTION_PLAN/03_3_STAGE_0_1_IMPLEMENTATION_TASKS_AND_FOOTPRINT.md | Planning | Active |  |
| DOC-PLAN-032 | planning/01/01_IR_EXECUTION_PLAN/04_4_CROSS_AGENT_COORDINATION.md | Planning | Active |  |
| DOC-PLAN-050 | planning/01/01_IR_EXECUTION_PLAN/05_5_STAGE_2_6_DETAILED_PLAN.md | Planning | Active |  |
| DOC-PLAN-051 | planning/01/01_IR_EXECUTION_PLAN/06_6_STAGE_2_6_EXECUTION_BREAKDOWN.md | Planning | Active |  |
| DOC-PLAN-035 | planning/01/01_IR_EXECUTION_PLAN/07_7_DATA_PLATFORM_SCENARIO_MAPPING.md | Planning | Active |  |
| DOC-PLAN-036 | planning/01/01_IR_EXECUTION_PLAN/08_8_EFFORT_RISK_DECISIONS_AND_REFERENCES.md | Planning | Active |  |
| DOC-PLAN-038 | planning/02/01_ENTERPRISE_AGENTIC_PLATFORM_CUTOVER_PLAYBOOK.md | Planning | Active | Docker-first cutover plan |
| DOC-PLAN-039 | planning/02/02_CROSS_DIALOG_CONTINUITY_PROTOCOL.md | Planning | Active | Cross-dialog recovery contract |
| DOC-PLAN-040 | planning/02/03_EXECUTION_CHECKPOINT_LOG_TEMPLATE.md | Template | Active | Checkpoint log template |
| DOC-PLAN-042 | planning/02/05_TOOLCHAIN_INTEGRATION_AND_REPLACEMENT_MATRIX.md | Planning | Active | Tool ownership and replacement matrix |
| DOC-PLAN-043 | planning/02/06_UNATTENDED_EXECUTION_FULL_ROADMAP.md | Planning | Active | Unattended end-to-end stage roadmap |
| DOC-PLAN-053 | planning/02/08_AGENTIC_TOOLCHAIN_RUNTIME_STACK.md | Planning | Active | Docker-first runtime surface for external agentic tools |
| DOC-PLAN-044 | planning/02/09_PROVIDER_READINESS_BOUNDARY_PRODUCTIONIZATION_PLAN.md | Planning | Active | Provider-readiness boundary productionization contract |
| DOC-PLAN-046 | planning/02/11_PROVIDER_AUTHORITY_ACCEPTANCE_GATE_CATALOG.md | Planning | Active | Unified provider-authority gate catalog and evidence rules |
| DOC-PLAN-047 | planning/02/12_CUTOVER_STAGE_ORCHESTRATION_PROTOCOL.md | Spec | Active | Semantic unattended stage orchestration protocol |
| DOC-PLAN-055 | planning/02/14_OPENSPEC_INVENTORY_AND_CUTOVER_MATRIX.md | Planning | Active | OpenSpec inventory baseline and deterministic cutover matrix |
| DOC-PLAN-056 | planning/02/15_OPERATIONAL_CLOSEOUT_PILOT_CHECKLIST_AND_DRY_RUN.md | Planning | Active | Operational closeout pilot checklist and dry-run protocol |
| DOC-PLAN-037 | planning/02/README.md | Index | Active | Enterprise cutover index |
| DOC-PLAN-005 | planning/README.md | Index | Active |  |
| DOC-PLAN-057 | planning/next-steps-roadmap-appendix.md | Spec | Active |  |
| DOC-PLAN-058 | planning/next-steps-roadmap.md | Spec | Active |  |

---

## Version History

| Version | Date | Summary |
| ------- | ---- | ------- |
| 1.0 | 2026-03-23 | Regenerated from `docs/_meta/registry.toml` and `taxonomy.toml`. |
