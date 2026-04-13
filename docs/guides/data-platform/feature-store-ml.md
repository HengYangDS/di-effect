# Data Platform - Feature Store and ML

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)

## Contents

- [Scope and Principles](#scope-and-principles)
- [Minimal Contract](#minimal-contract)
- [Integration Patterns](#integration-patterns)
- [Stage 5 PoC Evidence](#stage-5-poc-evidence)
- [Adapter Deliverables (Minimum)](#adapter-deliverables-minimum)
- [Operational Guardrails](#operational-guardrails)
- [What This Guide Does Not Redesign](#what-this-guide-does-not-redesign)

______________________________________________________________________

## Scope and Principles

> **Goal**: Enable feature workflows without coupling core to ML tooling.

Key takeaways:

- Features are treated as datasets with strong lineage and quality.
- Training/serving consistency is enforced by policy, not core logic.
- Feature stores are external systems integrated through adapters.
- Feature workflows reuse the same Spec -> Plan -> Run substrate.

______________________________________________________________________

## Minimal Contract

> **Goal**: Represent features with existing metadata keys.

| Metadata key      | Purpose                      | Example           |
| ----------------- | ---------------------------- | ----------------- |
| `catalog.name`    | feature group identity       | `features_orders` |
| `schema.name`     | feature schema name          | `features_v1`     |
| `schema.version`  | schema version               | `1.0.0`           |
| `quality.profile` | quality profile for features | `ml_standard`     |
| `lineage.emit`    | emit feature lineage         | `true`            |
| `ownership.team`  | operational owner            | `ml-platform`     |

Notes:

- Features are published like curated datasets.
- Model training references the dataset id, not raw sources.
- Policy keys follow the policy registry SSOT; see 02_01_METADATA_POLICY and Policy DSL - Metadata
  Keys.

______________________________________________________________________

## Integration Patterns

| Pattern               | Description                                  | When to use                |
| --------------------- | -------------------------------------------- | -------------------------- |
| Offline store         | warehouse/lakehouse feature tables           | batch training + analytics |
| Online store          | low-latency key/value or vector store        | real-time inference        |
| Hybrid sync           | offline generates online deltas              | consistency + low latency  |
| PIT training snapshot | point-in-time joins for training correctness | strict leakage prevention  |

Minimal example (feature publish):

```yaml
pipeline:
  metadata:
    catalog.name: features_orders
    schema.name: features_v1
    schema.version: 1.0.0
    quality.profile: ml_standard
    lineage.emit: true
steps:
  - name: build_features
    metadata:
      source.type: rdbms
      sink.type: file
      sink.format: parquet
```

______________________________________________________________________

## Stage 5 PoC Evidence

The Stage 5 feature store PoC demonstrates:

- PIT training snapshot -> feature engineering -> online feature publish.
- Training dataset generation with labels.
- Data quality checks for features + training datasets.
- Catalog + lineage visibility via data map snapshot.

Example script: [`examples/advanced_production/feature_store.py`](../../../examples/advanced_production/feature_store.py).

______________________________________________________________________

## Adapter Deliverables (Minimum)

> **Goal**: Make feature store integrations operational with minimal artifacts.

| Deliverable       | Description                         | Verification signal    |
| ----------------- | ----------------------------------- | ---------------------- |
| Feature registry  | feature group metadata + versioning | registry entry visible |
| Offline store     | curated feature dataset in storage  | dataset queryable      |
| Online sync       | delta sync or publish path          | serving freshness OK   |
| PIT training view | point-in-time training datasets     | leakage tests pass     |
| Observability     | training/serving skew metrics       | skew alert thresholds  |

______________________________________________________________________

## Operational Guardrails

- Enforce PIT joins for training datasets.
- Track training/serving skew via observability metrics.
- Define release gates for feature schema changes.

______________________________________________________________________

## What This Guide Does Not Redesign

- Feature store internals or model training frameworks.
- Online serving architectures or model monitoring engines.
