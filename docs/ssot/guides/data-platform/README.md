# Data Platform Guide

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](00_INTRO/02_OVERVIEW.md)

This directory contains the split Data Platform guide.

Large documents are split into section folders that share the parent file name (without `.md`). Use
the parent file as the entry point.

## Index

- [Data Platform - Fast Read](00_INTRO/01_FAST_READ.md) - one-page orientation
- [Data Platform - Overview](00_INTRO/02_OVERVIEW.md) - positioning, architecture, principles
- [Data Platform - DSL Core](01_DSL.md) - DSL contracts and minimal execution
- [Data Platform - Metadata Policy](02_METADATA_POLICY.md) - metadata rules and validation order
- [Data Platform - Orchestration Adapters](03_ADAPTERS.md) - adapter contracts, parity, mapping
- [Data Platform - Connectors and IO](04_CONNECTORS/README.md) - connectors and IO (index)
- [Data Platform - PIT and CDC](05_PIT_CDC/README.md) - PIT/CDC (index)

**Continued**:

- [Data Platform - Governance and Observability](06_GOVERNANCE_OBSERVABILITY.md) - governance,
  audit, lineage,
  quality
- [Data Platform - Operations Runbook](07_OPERATIONS/README.md) - operations runbook (index)
- [Data Platform - BI and Consumption](08_BI_CONSUMPTION.md) - BI/semantic layer and consumption
- [Data Platform - Streaming and Real-time](09_STREAMING_REALTIME.md) - streaming and real-time
- [Data Platform - Feature Store and ML](10_FEATURE_STORE_ML.md) - feature store and ML
- [Data Platform - Data APIs and Sharing](11_DATA_APIS_SHARING.md) - data APIs and sharing
- [Data Platform - Integration Recommendations](12_INTEGRATION_RECOMMENDATIONS.md) - integration
  recommendations
- [Data Platform - Spec/Plan/Runner Architecture](13_SPEC_PLAN_RUNNER.md) - Spec/Plan/Runner
  architecture and SSOT coverage
- [Data Domain and Business Domain Modeling](14_DOMAIN_MODELING.md) - data and business domain
  modeling (calendar,
  symbology, universe, PIT)
- [Reference Services (Calendar, Symbology, Universe)](15_REFERENCE_SERVICES.md) - reference
  services (calendar, symbology,
  universe, chains)
- [Data Platform - Quant Blueprint (Centralized, Non-Colo)](16_QUANT_PLATFORM_BLUEPRINT.md) - quant
  platform blueprint
  (centralized, non-colo)
- [Data Platform - IR Execution Architecture](17_IR_EXECUTION_ARCHITECTURE.md) - IR execution
  architecture and
  migration

**Continued**:

- [Data Platform - Appendix](90_APPENDIX.md) - appendices and extended matrices

---

## Reference Scenario

Data platform is the reference scenario for the di-effect architecture. It exercises every layer
(spec -> compile -> plan -> run) and anchors the Dao -> Fa -> Shu -> Yong narrative in a concrete,
auditable workflow. See [Data Platform - Overview](00_INTRO/02_OVERVIEW.md) for the map and
[Data Platform - Spec/Plan/Runner Architecture](13_SPEC_PLAN_RUNNER.md) for the execution protocol.
The overview also
captures cross-scenario convergence and the evolution path from data platform baseline to ML/BI/AI
surfaces.

---

## Organization Rules (Minimal)

- Use a single numeric prefix for ordering (`01_`, `02_`, ...); avoid double prefixes.
- Avoid double numeric prefixes in file names (no `01_01_...` or `04_CONNECTORS/04_01_...`).
- Use subdirectories for deep topics (intro, connectors, PIT/CDC, operations).
- Split a document if it grows beyond a single focused concern.
- Update this index and reader paths whenever a new document is added.
- Keep cross-links relative and stable.

---

## Reader Paths

- **Fast read**: [Data Platform - Fast Read](00_INTRO/01_FAST_READ.md) ->
  [Data Platform - Overview](00_INTRO/02_OVERVIEW.md) (reference map)
- **DSL author**: [Data Platform - Overview](00_INTRO/02_OVERVIEW.md) -> [Data Platform - DSL
  Core](01_DSL.md) ->
  [Data Platform - Metadata Policy](02_METADATA_POLICY.md) ->
  [Data Platform - Connectors and IO - SQL and DolphinDB](04_CONNECTORS/03_SQL_DOLPHINDB.md)
- **Adapter implementer**: [Data Platform - Overview](00_INTRO/02_OVERVIEW.md) ->
  [Data Platform - Orchestration Adapters](03_ADAPTERS.md) ->
  [Data Platform - Connectors and IO - Distributed Compute](04_CONNECTORS/01_DISTRIBUTED_COMPUTE.md)
- **IR architect**: [Data Platform - Overview](00_INTRO/02_OVERVIEW.md) ->
  [Data Platform - Spec/Plan/Runner Architecture](13_SPEC_PLAN_RUNNER.md) ->
  [Data Platform - IR Execution Architecture](17_IR_EXECUTION_ARCHITECTURE.md)
- **Platform owner**: [Data Platform - Overview](00_INTRO/02_OVERVIEW.md) ->
  [Data Platform - Governance and Observability](06_GOVERNANCE_OBSERVABILITY.md) ->
  [Data Platform - Operations Runbook - Platform Baseline](07_OPERATIONS/01_PLATFORM_BASELINE.md) ->
  [Data Platform - Operations Runbook - Reliability and
  Integration](07_OPERATIONS/04_RELIABILITY_INTEGRATION.md)
- **Quant research (A-share mid/low freq)**: [Data Platform - Overview](00_INTRO/02_OVERVIEW.md) ->
  [Data Platform - Connectors and IO - A-Share Mid/Low-Frequency Quant
  Scenario](04_CONNECTORS/13_A_SHARE_MIDLOW_FREQ_POC.md) ->
  [Data Platform - PIT and CDC - PIT for A-Share Fundamentals (Three
  Statements)](05_PIT_CDC/08_FUNDAMENTAL_PIT_A_SHARE.md)
- **Ops/on-call**: [Data Platform - PIT and CDC - Operations and
  Recovery](05_PIT_CDC/02_OPERATIONS_RECOVERY.md) ->
  [Data Platform - Operations Runbook - Performance and
  Backfill](07_OPERATIONS/02_PERFORMANCE_BACKFILL.md) ->
  [Data Platform - Operations Runbook - Operational
  Checklist](07_OPERATIONS/05_OPERATIONAL_CHECKLIST.md)
- **BI/analytics**: [Data Platform - Overview](00_INTRO/02_OVERVIEW.md) ->
  [Data Platform - BI and Consumption](08_BI_CONSUMPTION.md) ->
  [Data Platform - Governance and Observability](06_GOVERNANCE_OBSERVABILITY.md)
- **Integrations**: [Data Platform - Integration Recommendations](12_INTEGRATION_RECOMMENDATIONS.md)
  ->
  [Data Platform - Governance and Observability](06_GOVERNANCE_OBSERVABILITY.md)
- **Source resilience**:
  [Data Platform - Source Resilience Cheatsheet](04_CONNECTORS/04_SOURCE_RESILIENCE_CHEATSHEET.md)
  -> [Data Platform - Operations Runbook - Reliability and
  Integration](07_OPERATIONS/04_RELIABILITY_INTEGRATION.md)
- **Incident response**:
  [Data Platform - Operations Runbook - Incident Template
  (Minimal)](07_OPERATIONS/06_INCIDENT_TEMPLATE.md)
- **Domain modeling**: [Data Domain and Business Domain Modeling](14_DOMAIN_MODELING.md) ->
  [Data Platform - PIT and CDC - Foundations](05_PIT_CDC/01_FOUNDATIONS.md)
- **CSV options**: [CSV Options and Dialect Model](04_CONNECTORS/14_CSV_OPTIONS.md) ->
  [Data Platform - DSL Core](01_DSL.md)
- **Reference services**: [Reference Services (Calendar, Symbology,
  Universe)](15_REFERENCE_SERVICES.md) ->
  [Data Domain and Business Domain Modeling](14_DOMAIN_MODELING.md)

Back: [Guides Index](../README.md)
