# Data Platform Guide

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [00_INTRO/02_OVERVIEW.md](00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

This directory contains the split Data Platform guide.

Large documents are split into section folders that share the parent file name (without `.md`). Use
the parent file as the entry point.

## Index

- [00_INTRO/01_FAST_READ.md](00_INTRO/01_FAST_READ.md) - one-page orientation
- [00_INTRO/02_OVERVIEW.md](00_INTRO/02_OVERVIEW.md) - positioning, architecture, principles
- [01_DSL.md](01_DSL.md) - DSL contracts and minimal execution
- [02_METADATA_POLICY.md](02_METADATA_POLICY.md) - metadata rules and validation order
- [03_ADAPTERS.md](03_ADAPTERS.md) - adapter contracts, parity, mapping
- [04_CONNECTORS/README.md](04_CONNECTORS/README.md) - connectors and IO (index)
- [05_PIT_CDC/README.md](05_PIT_CDC/README.md) - PIT/CDC (index)

**Continued**:

- [06_GOVERNANCE_OBSERVABILITY.md](06_GOVERNANCE_OBSERVABILITY.md) - governance, audit, lineage,
  quality
- [07_OPERATIONS/README.md](07_OPERATIONS/README.md) - operations runbook (index)
- [08_BI_CONSUMPTION.md](08_BI_CONSUMPTION.md) - BI/semantic layer and consumption
- [09_STREAMING_REALTIME.md](09_STREAMING_REALTIME.md) - streaming and real-time
- [10_FEATURE_STORE_ML.md](10_FEATURE_STORE_ML.md) - feature store and ML
- [11_DATA_APIS_SHARING.md](11_DATA_APIS_SHARING.md) - data APIs and sharing
- [12_INTEGRATION_RECOMMENDATIONS.md](12_INTEGRATION_RECOMMENDATIONS.md) - integration
  recommendations
- [13_SPEC_PLAN_RUNNER.md](13_SPEC_PLAN_RUNNER.md) - Spec/Plan/Runner architecture and SSOT coverage
- [14_DOMAIN_MODELING.md](14_DOMAIN_MODELING.md) - data and business domain modeling (calendar,
  symbology, universe, PIT)
- [15_REFERENCE_SERVICES.md](15_REFERENCE_SERVICES.md) - reference services (calendar, symbology,
  universe, chains)
- [16_QUANT_PLATFORM_BLUEPRINT.md](16_QUANT_PLATFORM_BLUEPRINT.md) - quant platform blueprint
  (centralized, non-colo)
- [17_IR_EXECUTION_ARCHITECTURE.md](17_IR_EXECUTION_ARCHITECTURE.md) - IR execution architecture and
  migration

**Continued**:

- [90_APPENDIX.md](90_APPENDIX.md) - appendices and extended matrices

---

## Reference Scenario

Data platform is the reference scenario for the di-effect architecture. It exercises every layer
(spec -> compile -> plan -> run) and anchors the Dao -> Fa -> Shu -> Yong narrative in a concrete,
auditable workflow. See [00_INTRO/02_OVERVIEW.md](00_INTRO/02_OVERVIEW.md) for the map and
[13_SPEC_PLAN_RUNNER.md](13_SPEC_PLAN_RUNNER.md) for the execution protocol. The overview also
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

- **Fast read**: [00_INTRO/01_FAST_READ.md](00_INTRO/01_FAST_READ.md) ->
  [00_INTRO/02_OVERVIEW.md](00_INTRO/02_OVERVIEW.md) (reference map)
- **DSL author**: [00_INTRO/02_OVERVIEW.md](00_INTRO/02_OVERVIEW.md) -> [01_DSL.md](01_DSL.md) ->
  [02_METADATA_POLICY.md](02_METADATA_POLICY.md) ->
  [04_CONNECTORS/03_SQL_DOLPHINDB.md](04_CONNECTORS/03_SQL_DOLPHINDB.md)
- **Adapter implementer**: [00_INTRO/02_OVERVIEW.md](00_INTRO/02_OVERVIEW.md) ->
  [03_ADAPTERS.md](03_ADAPTERS.md) ->
  [04_CONNECTORS/01_DISTRIBUTED_COMPUTE.md](04_CONNECTORS/01_DISTRIBUTED_COMPUTE.md)
- **IR architect**: [00_INTRO/02_OVERVIEW.md](00_INTRO/02_OVERVIEW.md) ->
  [13_SPEC_PLAN_RUNNER.md](13_SPEC_PLAN_RUNNER.md) ->
  [17_IR_EXECUTION_ARCHITECTURE.md](17_IR_EXECUTION_ARCHITECTURE.md)
- **Platform owner**: [00_INTRO/02_OVERVIEW.md](00_INTRO/02_OVERVIEW.md) ->
  [06_GOVERNANCE_OBSERVABILITY.md](06_GOVERNANCE_OBSERVABILITY.md) ->
  [07_OPERATIONS/01_PLATFORM_BASELINE.md](07_OPERATIONS/01_PLATFORM_BASELINE.md) ->
  [07_OPERATIONS/04_RELIABILITY_INTEGRATION.md](07_OPERATIONS/04_RELIABILITY_INTEGRATION.md)
- **Quant research (A-share mid/low freq)**: [00_INTRO/02_OVERVIEW.md](00_INTRO/02_OVERVIEW.md) ->
  [04_CONNECTORS/13_A_SHARE_MIDLOW_FREQ_POC.md](04_CONNECTORS/13_A_SHARE_MIDLOW_FREQ_POC.md) ->
  [05_PIT_CDC/08_FUNDAMENTAL_PIT_A_SHARE.md](05_PIT_CDC/08_FUNDAMENTAL_PIT_A_SHARE.md)
- **Ops/on-call**: [05_PIT_CDC/02_OPERATIONS_RECOVERY.md](05_PIT_CDC/02_OPERATIONS_RECOVERY.md) ->
  [07_OPERATIONS/02_PERFORMANCE_BACKFILL.md](07_OPERATIONS/02_PERFORMANCE_BACKFILL.md) ->
  [07_OPERATIONS/05_OPERATIONAL_CHECKLIST.md](07_OPERATIONS/05_OPERATIONAL_CHECKLIST.md)
- **BI/analytics**: [00_INTRO/02_OVERVIEW.md](00_INTRO/02_OVERVIEW.md) ->
  [08_BI_CONSUMPTION.md](08_BI_CONSUMPTION.md) ->
  [06_GOVERNANCE_OBSERVABILITY.md](06_GOVERNANCE_OBSERVABILITY.md)
- **Integrations**: [12_INTEGRATION_RECOMMENDATIONS.md](12_INTEGRATION_RECOMMENDATIONS.md) ->
  [06_GOVERNANCE_OBSERVABILITY.md](06_GOVERNANCE_OBSERVABILITY.md)
- **Source resilience**:
  [04_CONNECTORS/04_SOURCE_RESILIENCE_CHEATSHEET.md](04_CONNECTORS/04_SOURCE_RESILIENCE_CHEATSHEET.md)
  -> [07_OPERATIONS/04_RELIABILITY_INTEGRATION.md](07_OPERATIONS/04_RELIABILITY_INTEGRATION.md)
- **Incident response**:
  [07_OPERATIONS/06_INCIDENT_TEMPLATE.md](07_OPERATIONS/06_INCIDENT_TEMPLATE.md)
- **Domain modeling**: [14_DOMAIN_MODELING.md](14_DOMAIN_MODELING.md) ->
  [05_PIT_CDC/01_FOUNDATIONS.md](05_PIT_CDC/01_FOUNDATIONS.md)
- **CSV options**: [04_CONNECTORS/14_CSV_OPTIONS.md](04_CONNECTORS/14_CSV_OPTIONS.md) ->
  [01_DSL.md](01_DSL.md)
- **Reference services**: [15_REFERENCE_SERVICES.md](15_REFERENCE_SERVICES.md) ->
  [14_DOMAIN_MODELING.md](14_DOMAIN_MODELING.md)

Back: [../README.md](../README.md)
