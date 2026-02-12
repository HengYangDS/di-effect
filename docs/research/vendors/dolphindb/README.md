# DolphinDB Official Docs Review and Quant Platform Fit (Research)

- Status: Draft
- Updated: 2026-02-12
- Scope: Review of DolphinDB official docs and release notes (baseline version per DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md`)
- Note: Independent research; not part of the SSOT corpus
- Normative language: Advisory only; SSOT is binding

---

## SSOT References

| SSOT doc | Path |
| --- | --- |
| SQL DolphinDB connector | `docs/ssot/guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB.md` |
| DolphinDB POC | `docs/ssot/guides/data-platform/04_CONNECTORS/09_RDBMS_DOLPHINDB_POC.md` |
| Quant daily E2E | `docs/ssot/guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E.md` |
| Governance observability | `docs/ssot/guides/data-platform/06_GOVERNANCE_OBSERVABILITY.md` |
| Hot path SLA runbook | `docs/ssot/guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md` |

---

## Clarifications

- Phases 0-4 are internal adoption gates for this evaluation, not vendor-defined phases.
- This research set does not imply implementation status; verify in code and SSOT.

---

## Reading Guide

| Goal | Start | Follow |
| --- | --- | --- |
| Fast fit check | DDB-01.01 in `docs/research/vendors/dolphindb/sections/01_overview_summary.md` | DDB-01.07 in `docs/research/vendors/dolphindb/sections/01_compatibility_risks.md`; DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md` |
| POC planning | DDB-02.01 in `docs/research/vendors/dolphindb/sections/02_poc_validation.md` | DDB-07.05 in `docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md`; DDB-09.01 in `docs/research/vendors/dolphindb/sections/09_evidence_pack.md` |
| Ecosystem integration | DDB-03.09 in `docs/research/vendors/dolphindb/sections/03_ecosystem_integrations.md` | DDB-17.01 in `docs/research/vendors/dolphindb/sections/17_integration_map.md` |
| Plugin inventory | DDB-03.09.07 in `docs/research/vendors/dolphindb/sections/03_ecosystem_integrations.md` | DDB-09.01 in `docs/research/vendors/dolphindb/sections/09_evidence_pack.md` |

---

## Next Big Plan (At-a-Glance)

- Phase 0: scope, data inventory, SLA targets, and license decisions (per DDB-17.09.01 in `docs/research/vendors/dolphindb/sections/17_phase0_assess_design.md`).
- Phase 1: POC with L1/L2/L3 validation and evidence pack (per DDB-17.09.02 in `docs/research/vendors/dolphindb/sections/17_phase1_poc.md`, DDB-07.05 in `docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md`, DDB-09.01 in `docs/research/vendors/dolphindb/sections/09_evidence_pack.md`).
- Phase 2: pilot with HA, monitoring, access controls, and governance templates (per DDB-17.09.03 in `docs/research/vendors/dolphindb/sections/17_phase2_pilot.md`).
- Phase 3: scale multi-tenant operations, cost control, and runbooks (per DDB-17.09.04 in `docs/research/vendors/dolphindb/sections/17_phase3_scale.md`; GOV-04.07 in `docs/research/platform/governance/sections/04_release_acceptance.md`, GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`).
- Phase 4: optimize ROI, performance tuning, and reliability hardening (per DDB-17.09.05 in `docs/research/vendors/dolphindb/sections/17_phase4_optimize.md`).

---

## Key Anchors

- L1/L2/L3 acceptance thresholds: DDB-07.05 in `docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md`.
- Evidence pack template: DDB-09.01 in `docs/research/vendors/dolphindb/sections/09_evidence_pack.md`.
- Ecosystem integration and extensions: DDB-03.09 in `docs/research/vendors/dolphindb/sections/03_ecosystem_integrations.md`.
- Phase gates and milestones: DDB-17.06 in `docs/research/vendors/dolphindb/sections/17_roadmap_milestones.md`.
- Detailed phase plan: DDB-17.09 in `docs/research/vendors/dolphindb/sections/17_phase_plan_detailed_intro.md`.
- Version facts and limits: DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md`.
- SSOT promotion map: DDB-17.10 in `docs/research/vendors/dolphindb/sections/17_ssot_promotion_map.md`.

---

## Evidence Pack and Governance Gate Map

Use this map to align the POC evidence pack (DDB-09.01 in `docs/research/vendors/dolphindb/sections/09_evidence_pack.md`) with governance release gates.

| Evidence pack artifact | Governance gate or template | Notes |
| --- | --- | --- |
| `sla_metrics.csv` | GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`, GOV-04.07 in `docs/research/platform/governance/sections/04_release_acceptance.md` | Use L1/L2/L3 baselines for acceptance. |
| `health_snapshot.json` | GOV-03.01 in `docs/research/platform/governance/sections/03_health_score.md`, GOV-06.06 in `docs/research/platform/governance/sections/06_data_map_fields.md` | Health score and data map fields must match. |
| `quality_report.json` | GOV-02.03 in `docs/research/platform/governance/sections/02_quality_gates.md`, GOV-07.01 in `docs/research/platform/governance/sections/07_quality_drift.md` | Quality gates and drift thresholds. |
| `backfill_report.json` | GOV-05.02 in `docs/research/platform/governance/sections/05_replay_orchestration.md`, GOV-07.02 in `docs/research/platform/governance/sections/07_reconciliation_pipeline.md` | Replay and reconciliation evidence. |
| `lineage_snapshot.json` | GOV-02.06 in `docs/research/platform/governance/sections/02_lineage_events.md`, GOV-09.03 in `docs/research/platform/governance/sections/09_data_map_sync.md` | Lineage coverage and sync checks. |
| `audit_report.json` | GOV-05.08 in `docs/research/platform/governance/sections/05_audit_report.md`, GOV-09.06 in `docs/research/platform/governance/sections/09_security_baseline.md` | Access and change audit coverage. |
| `ops_drill.md` | GOV-03.03 in `docs/research/platform/governance/sections/03_drill_checklist.md`, GOV-09.04 in `docs/research/platform/governance/sections/09_chaos_drills.md` | Drill evidence supports release gates. |
| `plugin_inventory.json` | DDB-03.09 in `docs/research/vendors/dolphindb/sections/03_ecosystem_integrations.md` | Plugin versions and node coverage. |
| `connector_versions.json` | DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md` | SDK and connector baselines. |

Notes:

- For release acceptance, add `release_notes.md`, `runbook.md`, and `diff_report.md` per GOV-04.07 in `docs/research/platform/governance/sections/04_release_acceptance.md`.

---

## Template Placeholder Conventions

- Placeholders are not policy keys unless they begin with `policy.`.
- DDL placeholders (`PARTITION_START_DATE`, `PARTITION_END_DATE`, `HASH_BUCKETS`) resolve from partition policy and sizing in Phase 0/1.
- Streaming placeholders (`WINDOW_MS`) resolve from `policy.metric.window.*` or runbook defaults (convert to milliseconds).
- Load test placeholders (`ROW_COUNT`, `BATCH_SIZE`, `PRICE_MAX`, `SIZE_MAX`, `SYMBOLS`, `PRIMARY_SYMBOL`) resolve from the load test plan.
- Contract placeholders (`POLICY_TIMEOUT_MS`, `ROW_LIMIT`, `BATCH_SIZE`) resolve from tier policy keys and dataset contracts (convert timeouts to milliseconds).

---

## Structure

- This research set is split into smaller parts with a new numbering scheme for clarity.
- Headings and references use `DDB-XX.YY` or `DDB-XX.YY.ZZ` (zero-padded) and pair with a file path.
- Platform governance templates live in `docs/research/platform/governance/README.md`.

| Part | Focus |
| --- | --- |
| 01-04 | Baseline, capabilities, architecture, governance fit |
| 05-08 | Implementation playbook and templates |
| 09-12 | Operations and runbooks |
| 13-15 | Delivery, scale, downstream |
| 16-17 | Advanced topics and closeout |
| 90 | References |

```{toctree}
:caption: 01-04 Baseline and Fit
:maxdepth: 1

sections/01_overview_summary
sections/01_capability_landscape
sections/01_streaming_unified_batch
sections/01_release_highlights
sections/01_sdk_plugin_updates
sections/01_compatibility_risks
sections/01_fit_assessment
sections/01_version_facts
sections/02_poc_validation
sections/02_learning_path
sections/02_forward_plan
sections/02_strategy_engine_matching
sections/02_strategy_modeling_partitioning
sections/02_strategy_batch_stream
sections/02_strategy_pipeline_topology
sections/02_strategy_ecosystem_governance
sections/02_strategy_roadmap
sections/03_architecture_overview
sections/03_data_models_partitioning
sections/03_streaming_patterns
sections/03_ecosystem_integrations
sections/03_performance_security
sections/03_roadmap_acceptance
sections/03_decision_matrices
sections/04_lifecycle_tiers
sections/04_consistency_quality
sections/04_capacity_baselines
sections/04_reliability_recovery
sections/04_security_access
```

```{toctree}
:caption: 05-08 Implementation and Templates
:maxdepth: 1

sections/05_execution_checklist
sections/05_reference_blueprint
sections/05_observability_alerting
sections/05_validation_matrix
sections/05_risk_and_migration
sections/06_risks_and_capacity
sections/06_org_raci
sections/06_tactical_plan
sections/06_schema_script_standards
sections/06_baseline_load_test
sections/06_canary_rollback
sections/06_acceptance_optimizations
sections/07_templates_ddl
sections/07_batch_stream_script
sections/07_load_test_script
sections/07_poc_l1_checklist
sections/07_poc_acceptance_metrics
sections/07_poc_test_matrix
sections/07_source_onboarding
sections/07_poc_execution_cadence
sections/08_templates_streaming_ddl_core
sections/08_stream_engine_examples
sections/08_streaming_sql_cep
sections/08_templates_streaming_quality
sections/08_ddl_cash_corp_actions
sections/08_ddl_risk_nav
sections/08_ddl_signals
sections/08_pipeline_skeleton
sections/08_query_templates
sections/08_load_test_skeleton
```

```{toctree}
:caption: 09-12 Ops and Runbooks
:maxdepth: 1

sections/09_evidence_pack
sections/09_subscription_fault_tolerance
sections/09_patch_backfill
sections/09_pit_cdc
sections/09_query_optimization
sections/09_performance_tuning
sections/10_ops_metadata_isolation
sections/10_ops_release_management
sections/10_ops_productization_service
sections/10_ops_delivery_flow
sections/10_ops_sli_slo
sections/10_ops_runbook
sections/10_ops_ingest_standardization
sections/10_ops_schema_evolution
sections/11_serving_views
sections/11_testing_and_gates
sections/11_people_and_improvement
sections/11_contracts_and_versioning
sections/11_quality_dictionary
sections/11_audit_isolation
sections/11_service_interfaces
sections/12_ops_scripts
sections/12_domain_dictionary
sections/12_regression_scenarios
sections/12_interface_contracts
sections/12_monitoring_dashboard
sections/12_capacity_estimation
sections/12_partition_tuning
sections/12_resource_governance
sections/12_release_mechanism
sections/12_multi_cluster_collab
```

```{toctree}
:caption: 13-15 Delivery and Scale
:maxdepth: 1

sections/13_ops_checklists
sections/13_catalog_security
sections/13_end_to_end_path
sections/13_alignment_di_effect
sections/13_promotion_checklist
sections/14_sla_budget_and_gates
sections/14_scale_assumptions
sections/14_cost_and_ops_governance
sections/14_multi_market_and_dr
sections/14_multi_asset_models
sections/14_index_and_late_data
sections/14_environment_release
sections/15_downstream_consumption
sections/15_export_exchange_formats
sections/15_training_data
sections/15_scale_out_strategy
sections/15_governance_templates_note
```

```{toctree}
:caption: 16-17 Advanced and Closeout
:maxdepth: 1

sections/16_perf_and_profiling
sections/16_streaming_cep
sections/16_import_throughput
sections/16_script_versioning
sections/16_multi_model_mapping
sections/16_diagnostics_and_capacity
sections/17_integration_map
sections/17_query_isolation
sections/17_config_baselines
sections/17_pitfalls
sections/17_conclusion_closeout
sections/17_roadmap_milestones
sections/17_phase1_execution
sections/17_phase1_evidence_pack
sections/17_phase_plan_detailed_intro
sections/17_phase0_assess_design
sections/17_phase1_poc
sections/17_phase2_pilot
sections/17_phase3_scale
sections/17_phase4_optimize
sections/17_ssot_promotion_map
```

```{toctree}
:caption: 90 References
:maxdepth: 1

sections/90_references
```
