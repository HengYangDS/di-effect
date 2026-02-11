# Platform Governance and Operations Templates (Research)

- Status: Draft
- Updated: 2026-02-11
- Scope: platform governance templates, runbooks, and metrics
- Note: Independent research; not part of the SSOT corpus
- Normative language: Advisory only; SSOT is binding
- SSOT references:
  - [06_GOVERNANCE_OBSERVABILITY.md](../../../ssot/guides/data-platform/06_GOVERNANCE_OBSERVABILITY.md)
  - [03_GOVERNANCE_COMPLIANCE.md](../../../ssot/guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE.md)
  - [04_RELIABILITY_INTEGRATION.md](../../../ssot/guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION.md)
  - [07_HOT_PATH_SLA_RUNBOOK.md](../../../ssot/guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md)
  - [14_DOMAIN_MODELING.md](../../../ssot/guides/data-platform/14_DOMAIN_MODELING.md)

---

## Structure

- This research set is split into smaller parts with a new numbering scheme for clarity.

| Part | Focus |
| --- | --- |
| 01-03 | Data products, access standards, metadata/runbooks |
| 04-06 | Performance/cost, isolation/ops, SLA/suppliers |
| 07-09 | Quality, ML/research governance, observability/contracts |
| 10-13 | Cross-region lifecycle, change/finops, policy/audit, closeout |
| 90 | References |

## Key Anchors

- Evidence pack template and release gates: `sections/04_release_acceptance_and_health.md` (4.7).
- SLA baselines and defaults: `sections/06_change_impact_and_baselines.md` (6.7).

```{toctree}
:caption: Sections
:maxdepth: 1

sections/01_hot_path_products
sections/01_e2e_example
sections/01_data_map_entity
sections/01_consumer_mapping
sections/01_batch_products
sections/01_pit_semantics
sections/02_access_masking
sections/02_ingest_matrix
sections/02_quality_gates
sections/02_research_prod_consistency
sections/02_naming_versioning
sections/02_lineage_events
sections/03_health_runbooks
sections/03_market_structure_fusion
sections/03_calendar_alignment
sections/03_risk_monitoring
sections/03_feature_service_consistency
sections/04_performance_and_replay
sections/04_cost_attribution
sections/04_maturity_and_asset_partition
sections/04_billing_and_capacity
sections/04_release_acceptance_and_health
sections/05_isolation_access
sections/05_ops_replay_orchestration
sections/05_ops_metric_query_governance
sections/05_ops_delivery_audit
sections/06_sla_incident_and_contracts
sections/06_sessions_and_vendor
sections/06_change_impact_and_baselines
sections/07_quality_drift
sections/07_reconciliation_pipeline
sections/07_backup_restore
sections/07_streaming_ha
sections/07_export_compliance
sections/07_governance_kpis
sections/08_feature_model_monitoring
sections/08_backtest_traceability
sections/08_calendars_and_rolls
sections/08_event_orchestration
sections/08_tenant_onboarding
sections/09_metrics_and_registry
sections/09_data_map_and_drills
sections/09_caching_and_security
sections/09_anomaly_self_healing
sections/10_cross_region_strategy
sections/10_value_and_portal
sections/10_lifecycle_and_incidents
sections/10_change_controls_and_contracts
sections/10_retirement_and_keys
sections/11_change_and_finops
sections/12_policy_and_audit
sections/13_closeout_and_pilot
sections/90_references
```
