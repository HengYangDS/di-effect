# Platform Governance and Operations Templates (Research)

- Status: Draft
- Updated: 2026-02-11
- Scope: platform governance templates, runbooks, and metrics
- Note: Independent research; not part of the SSOT corpus
- Normative language: Advisory only; SSOT is binding

---

## SSOT References

| SSOT doc | Path |
| --- | --- |
| Governance observability | `docs/ssot/guides/data-platform/06_GOVERNANCE_OBSERVABILITY.md` |
| Governance compliance | `docs/ssot/guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE.md` |
| Reliability integration | `docs/ssot/guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION.md` |
| Hot path SLA runbook | `docs/ssot/guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md` |
| Domain modeling | `docs/ssot/guides/data-platform/14_DOMAIN_MODELING.md` |

---

## Structure

- This research set is split into smaller parts with a new numbering scheme for clarity.
- Headings and references use `GOV-XX.YY` (zero-padded) and pair with a file path.

| Part | Focus |
| --- | --- |
| 01-03 | Data products, access standards, metadata/runbooks |
| 04-06 | Performance/cost, isolation/ops, SLA/suppliers |
| 07-09 | Quality, ML/research governance, observability/contracts |
| 10-13 | Cross-region lifecycle, change/finops, policy/audit, closeout |
| 90 | References |

---

## Key Anchors

- Evidence pack template and release gates: GOV-04.07 in `docs/research/platform/governance/sections/04_release_acceptance.md`.
- SLA baselines and defaults: GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`.

---

## Reading Guide

| Goal | Start | Follow |
| --- | --- | --- |
| Release acceptance | GOV-04.07 in `docs/research/platform/governance/sections/04_release_acceptance.md` | GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md` |
| Runbook coverage | GOV-03.02 in `docs/research/platform/governance/sections/03_runbook_template.md` | GOV-06.01 in `docs/research/platform/governance/sections/06_incident_escalation.md` |
| Quality and drift | GOV-02.03 in `docs/research/platform/governance/sections/02_quality_gates.md` | GOV-07.01 in `docs/research/platform/governance/sections/07_quality_drift.md` |

---

## Evidence Pack Alignment

- GOV-04.07 deliverables in `docs/research/platform/governance/sections/04_release_acceptance.md` are the canonical evidence pack for governance release.
- Vendor research templates should map into the GOV-04.07 deliverables list (`docs/research/platform/governance/sections/04_release_acceptance.md`).

---

## Template Placeholder Conventions

- Placeholders starting with `policy.` resolve via the policy registry and SSOT appendix.
- Non-policy placeholders (for example, `DATASET_ID`, `DATASET_TIER`, `SUPPORT_WINDOW`, `DEGRADATION_POLICY`, `DEPENDENCY_DATASET_ID`, `RETENTION_DAYS`, `SCHEMA_VERSION`) resolve from data contracts and the schema registry.
- Cache placeholders (for example, `CACHE_TTL_HOT_S`, `CACHE_TTL_COLD_S`) resolve from metadata keys such as `cache.ttl_s` or per-product contracts.

```{toctree}
:caption: 01-03 Products, Access, and Runbooks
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
sections/03_health_score
sections/03_runbook_template
sections/03_drill_checklist
sections/03_market_structure_fusion
sections/03_calendar_alignment
sections/03_risk_monitoring
sections/03_feature_service_consistency
```

```{toctree}
:caption: 04-06 Performance, Ops, and SLA
:maxdepth: 1

sections/04_performance_and_replay
sections/04_cost_attribution
sections/04_maturity_and_asset_partition
sections/04_billing_and_capacity
sections/04_release_acceptance
sections/04_health_alerts
sections/05_isolation_access
sections/05_replay_orchestration
sections/05_job_governance
sections/05_flow_control
sections/05_metric_definitions
sections/05_query_governance
sections/05_delivery_package
sections/05_audit_report
sections/06_incident_escalation
sections/06_sla_contracts
sections/06_trading_sessions
sections/06_vendor_failover
sections/06_change_impact
sections/06_data_map_fields
sections/06_sla_baselines
```

```{toctree}
:caption: 07-09 Quality, ML Governance, and Observability
:maxdepth: 1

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
sections/09_sla_metrics
sections/09_schema_registry
sections/09_data_map_sync
sections/09_chaos_drills
sections/09_caching_nearline
sections/09_security_baseline
sections/09_anomaly_self_healing
```

```{toctree}
:caption: 10-13 Change, Lifecycle, and Closeout
:maxdepth: 1

sections/10_cross_region_strategy
sections/10_platform_value
sections/10_portal_self_service
sections/10_retention_legal_hold
sections/10_incident_response
sections/10_change_freeze
sections/10_dependency_drills
sections/10_contract_tests
sections/10_retirement
sections/10_retirement_notice_windows
sections/10_key_lifecycle
sections/11_requirements_backlog
sections/11_cost_anomaly_alerts
sections/11_workload_classification
sections/11_change_announcements
sections/11_canary_dual_write
sections/11_tier_rules
sections/12_accountability_access
sections/12_error_budget_lineage
sections/12_data_map_audit_export
sections/12_masking_sampling
sections/12_api_compat_retention
sections/13_deliverables_closeout
sections/13_operations_handover
sections/13_metrics_risks_cadence
sections/13_training_enablement
sections/13_pilot_launch
```

```{toctree}
:caption: 90 References
:maxdepth: 1

sections/90_references
```
