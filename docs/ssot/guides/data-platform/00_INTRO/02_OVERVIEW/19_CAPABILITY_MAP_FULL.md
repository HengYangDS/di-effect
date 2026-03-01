# Capability Map (Full)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

> **Goal**: Show complete platform capabilities without over-designing internals.

Key takeaways:

- Core defines contracts and policies; adapters and external systems implement them.
- Each capability maps to a clear boundary (core policy, adapter implementation, or external
  system).

| Capability              | Contract surface                 | Boundary         | Coverage             |
| ----------------------- | -------------------------------- | ---------------- | -------------------- |
| Ingestion and IO        | `source.*`/`sink.*` + connectors | adapters         | Extension            |
| Orchestration + runtime | PipelineSpec + AdapterContext    | adapters         | Extension            |
| PIT/CDC/backfill        | `checkpoint.*` + `backfill.*`    | adapters         | Extension            |
| Catalog + lineage       | `catalog.*` + `lineage.emit`     | adapters         | Extension            |
| Data quality            | `quality.*`                      | adapters         | Extension            |
| Governance + audit      | `governance.*` + `audit.*`       | adapters + IAM   | Extension + External |
| Storage + serving       | dataset engines                  | external systems | External             |
| BI + semantic layer     | `bi.*` + catalog                 | adapters         | Extension            |
| Streaming + real-time   | `trigger.*` + stream connectors  | adapters         | Extension            |
| Feature store + ML      | feature metadata + lineage       | adapters         | Extension            |
| Data sharing + APIs     | `catalog.*` + access policies    | adapters         | Extension            |

Notes:

- “External” means the platform integrates but does not implement the engine.
- “Extension” means optional adapters provide the capability without core changes.
- See [Data Platform - Integration Recommendations](../../12_INTEGRATION_RECOMMENDATIONS.md) for
  practical
  integration options.

## Operating Model

| Mode             | Owner       | Delivery            |
| ---------------- | ----------- | ------------------- |
| Self-serve       | analyst/dev | scripts + metadata  |
| Platform-managed | platform    | adapters + policies |
| Hybrid           | shared      | gated promotion     |

Notes:

- The platform owns runtime policy and secrets.
- Users own scripts and metadata within policy bounds.
