# Data Quality, Observability, Catalog, Lineage

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Make quality/SLIs/metadata first-class without coupling core.

Key takeaways:

- Quality checks are policy-driven and adapter-executed.
- Lineage is dataset-based via `inputs/outputs`.
- Observability uses stable metric names and hooks.

Recommended integrations:

| Area       | Options                         | Notes             |
| ---------- | ------------------------------- | ----------------- |
| Validation | Great Expectations, Soda Core   | adapter-owned     |
| Contracts  | Pydantic v1, marshmallow        | schema validation |
| Catalog    | DataHub, OpenMetadata, Amundsen | metadata registry |
| Lineage    | OpenLineage                     | dataset lineage   |

PoC (data map + lineage + quality engines):

- Script: `examples/governance_and_quality/data_map_quality_lineage_poc.py`
- Outputs: `data_map_snapshot.json`, `lineage_graph.json`, `quality_reports.json`
- Engines:
  - Built-in checks: `di_effect_dataeng.quality`
  - Optional adapters: Great Expectations + Soda Core (`di_effect_dataeng.quality.engines`)
  - Optional engines are only executed when installed; the PoC reports availability.
  - Install extras (ENV-05, ENV-06).

DataHub emit PoC (catalog payloads):

- Script: `examples/governance_and_quality/datahub_emit_poc.py`
- Outputs: `datahub_payloads.json`, `datahub_emit_result.json`
- Emit toggle: `DI_EFFECT_DATAHUB_EMIT=1` (default is build-only)
- Target: `DI_EFFECT_DATAHUB_URL=http://localhost:8086` (DataHub GMS)
- Install adapter (ENV-07).

Quality + SLI policy keys:

| Policy                              | Meaning           | Notes                                      |
| ----------------------------------- | ----------------- | ------------------------------------------ |
| `quality.checks`                    | list of checks    | attach via metadata or `step.quality(...)` |
| `quality.severity`                  | `fail` or `warn`  | `warn` is non-blocking                     |
| `quality.profile`                   | profile name      | gate by policy                             |
| `obs.freshness_sla_s`               | freshness SLA     | emit in adapters or hooks                  |
| `obs.volume.min` / `obs.volume.max` | volume bounds     | enforce on IO                              |
| `obs.drift.method`                  | `psi`, `ks`, etc. | compute outside core                       |
| `obs.drift.threshold`               | threshold         | alert on breach                            |

Rules:

- Run checks in order.
- If a check fails with `severity='fail'`, stop and return failure; otherwise continue.
- Route failed data to quarantine datasets via output metadata.

Catalog + lineage surface:

| Surface         | Contract                                                                          | Notes                                               |
| --------------- | --------------------------------------------------------------------------------- | --------------------------------------------------- |
| Catalog adapter | `register_dataset(name, meta)`; `register_pipeline(spec)`                         | use `PipelineSpec.metadata` and `StepSpec.metadata` |
| Lineage export  | dataset lineage via `inputs/outputs`                                              | separate from task edges                            |
| Graph view      | `export_mermaid(spec)` => `graph LR` + nodes from steps + edges from `spec.edges` | human view                                          |
| OpenLineage     | emit events                                                                       | cross-platform lineage                              |
