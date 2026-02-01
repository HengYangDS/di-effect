# Data Platform Guide

This directory contains the split Data Platform guide.

## Index

- [00_01_FAST_READ.md](00_01_FAST_READ.md) - one-page orientation
- [00_02_OVERVIEW.md](00_02_OVERVIEW.md) - positioning, architecture, principles
- [01_01_DSL.md](01_01_DSL.md) - DSL contracts and minimal execution
- [02_01_METADATA_POLICY.md](02_01_METADATA_POLICY.md) - metadata rules and validation order
- [03_01_ADAPTERS.md](03_01_ADAPTERS.md) - adapter contracts, parity, mapping
- [04_CONNECTORS/README.md](04_CONNECTORS/README.md) - connectors and IO (index)
- [05_PIT_CDC/README.md](05_PIT_CDC/README.md) - PIT/CDC (index)

**Continued**:
- [06_01_GOVERNANCE_OBSERVABILITY.md](06_01_GOVERNANCE_OBSERVABILITY.md) - governance, audit, lineage, quality
- [07_OPERATIONS/README.md](07_OPERATIONS/README.md) - operations runbook (index)
- [08_01_BI_CONSUMPTION.md](08_01_BI_CONSUMPTION.md) - BI/semantic layer and consumption
- [09_01_STREAMING_REALTIME.md](09_01_STREAMING_REALTIME.md) - streaming and real-time
- [10_01_FEATURE_STORE_ML.md](10_01_FEATURE_STORE_ML.md) - feature store and ML
- [11_01_DATA_APIS_SHARING.md](11_01_DATA_APIS_SHARING.md) - data APIs and sharing
- [12_01_INTEGRATION_RECOMMENDATIONS.md](12_01_INTEGRATION_RECOMMENDATIONS.md) - integration recommendations

**Continued**:
- [90_01_APPENDIX.md](90_01_APPENDIX.md) - appendices and extended matrices

## Organization Rules (Minimal)

- Use a numeric prefix for ordering (`00_`, `01_`, `02_`); avoid lettered suffixes.
- Use subdirectories for deep topics (connectors, PIT/CDC, operations).
- Split a document if it grows beyond a single focused concern.
- Update this index and reader paths whenever a new document is added.
- Keep cross-links relative and stable.

## Reader Paths

- **Fast read**: [00_01_FAST_READ.md](00_01_FAST_READ.md) -> [00_02_OVERVIEW.md](00_02_OVERVIEW.md)
- **DSL author**: [00_02_OVERVIEW.md](00_02_OVERVIEW.md) -> [01_01_DSL.md](01_01_DSL.md) -> [02_01_METADATA_POLICY.md](02_01_METADATA_POLICY.md) -> [04_CONNECTORS/04_03_SQL_DOLPHINDB.md](04_CONNECTORS/04_03_SQL_DOLPHINDB.md)
- **Adapter implementer**: [00_02_OVERVIEW.md](00_02_OVERVIEW.md) -> [03_01_ADAPTERS.md](03_01_ADAPTERS.md) -> [04_CONNECTORS/04_01_DISTRIBUTED_COMPUTE.md](04_CONNECTORS/04_01_DISTRIBUTED_COMPUTE.md)
- **Platform owner**: [00_02_OVERVIEW.md](00_02_OVERVIEW.md) -> [06_01_GOVERNANCE_OBSERVABILITY.md](06_01_GOVERNANCE_OBSERVABILITY.md) -> [07_OPERATIONS/07_01_PLATFORM_BASELINE.md](07_OPERATIONS/07_01_PLATFORM_BASELINE.md) -> [07_OPERATIONS/07_04_RELIABILITY_INTEGRATION.md](07_OPERATIONS/07_04_RELIABILITY_INTEGRATION.md)
- **Ops/on-call**: [05_PIT_CDC/05_02_OPERATIONS_RECOVERY.md](05_PIT_CDC/05_02_OPERATIONS_RECOVERY.md) -> [07_OPERATIONS/07_02_PERFORMANCE_BACKFILL.md](07_OPERATIONS/07_02_PERFORMANCE_BACKFILL.md) -> [07_OPERATIONS/07_05_OPERATIONAL_CHECKLIST.md](07_OPERATIONS/07_05_OPERATIONAL_CHECKLIST.md)
- **BI/analytics**: [00_02_OVERVIEW.md](00_02_OVERVIEW.md) -> [08_01_BI_CONSUMPTION.md](08_01_BI_CONSUMPTION.md) -> [06_01_GOVERNANCE_OBSERVABILITY.md](06_01_GOVERNANCE_OBSERVABILITY.md)
- **Integrations**: [12_01_INTEGRATION_RECOMMENDATIONS.md](12_01_INTEGRATION_RECOMMENDATIONS.md) -> [06_01_GOVERNANCE_OBSERVABILITY.md](06_01_GOVERNANCE_OBSERVABILITY.md)
- **Source resilience**: [04_CONNECTORS/04_04_SOURCE_RESILIENCE_CHEATSHEET.md](04_CONNECTORS/04_04_SOURCE_RESILIENCE_CHEATSHEET.md) -> [07_OPERATIONS/07_04_RELIABILITY_INTEGRATION.md](07_OPERATIONS/07_04_RELIABILITY_INTEGRATION.md)
- **Incident response**: [07_OPERATIONS/07_06_INCIDENT_TEMPLATE.md](07_OPERATIONS/07_06_INCIDENT_TEMPLATE.md)

Back: [../README.md](../README.md)
