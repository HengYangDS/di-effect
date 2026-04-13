# Data Platform - Fast Read

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md)
- **Status**: Active
- **Last Updated**: 2026-03-31
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)

One-page orientation extracted from the guide entrypoint.

______________________________________________________________________

## Contents

- [What this guide is](#what-this-guide-is)
- [Core idea in 6 lines](#core-idea-in-6-lines)
- [Minimal flow](#minimal-flow)
- [Cross-scenario substrate](#cross-scenario-substrate)
- [Priority roadmap (batch-first, PIT required)](#priority-roadmap-batch-first-pit-required)
- [Where to go next](#where-to-go-next)

______________________________________________________________________

## What this guide is

> **Goal**: Provide a one-page orientation without adding new rules.

Key takeaways:

- Core stays small; integrations live in adapters/extensions.
- Code-as-config is default; policy lives in metadata.
- Orchestrators schedule; Injector runs; adapters map.
- Data platform is the reference scenario for the full di-effect substrate.

______________________________________________________________________

## Core idea in 6 lines

1. Define pipeline structure in code (DSL).
1. Keep scripts in files; reference by id/path.
1. Attach policy metadata to steps and pipeline.
1. Export to orchestrators via adapters (deterministic).
1. Runtime context is normalized; Result semantics are preserved.
1. Governance + observability are metadata-driven and adapter-emitted.

______________________________________________________________________

## Minimal flow

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  DSL["Pipeline DSL"] --> Export["Adapter export"] --> Orchestrator["Orchestrator"] --> Injector["Injector run"] --> Hooks["IO/Quality/Lineage"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class DSL,Export,Orchestrator,Injector,Hooks step
```

Minimum contracts:

- `inputs/outputs` define lineage.
- `release.version` pins pipeline releases; script registry hashes (`script.hash`) pin script
  artifacts.
- `resource.*` controls concurrency/resources.
- `quality.*` gates promotion.

Notes:

- Policy keys follow the policy registry SSOT; see [Data Platform - Metadata
  Policy](metadata-policy.md)
  and [Policy DSL - Metadata Keys](appendix.md#policy-dsl---metadata-keys).
- Signals such as `quality.pass` are emitted by adapters, not metadata keys.

______________________________________________________________________

## Cross-scenario substrate

> **Goal**: Show the shared core for data, ML, research, BI, and AI.

Key takeaways:

- One runtime: Result/Effect/Computation stay unchanged.
- One policy plane: metadata keys and validation rules are shared.
- One adapter contract: exports preserve determinism and Result boundaries.

See [Data Platform - Overview](data-platform-overview.md) for the full convergence map.

______________________________________________________________________

## Priority roadmap (batch-first, PIT required)

1. **Stage 0: Batch functional closure**: SQL/script ingestion, batch reads (RDBMS/MySQL primary,
   Redis/FTP/S3/OSS/files), DolphinDB sink, multi-sink fanout, CSV/Parquet/Arrow exports, minimal
   quality checks.
1. **Stage 1: CDC + PIT reliability**: CDC normalize + PIT merge (SCD2/zipper), idempotent merges,
   replay/backfill, data map snapshot, monitoring baseline (MySQL binlog/redo CDC first).
1. **Stage 2: Governance + consumption**: catalog/lineage, BI consumption, data map UI/search.
1. **Stage 3: Streaming extension**: Kafka/CDC streaming inputs and PIT parity.
1. **Stage 4: Compliance + cost**: RBAC/ABAC, redaction, audit retention, cost budgets.
1. **Stage 5: Feature store + ML readiness**: training snapshots, feature engineering, online
   feature publish, training dataset generation, quality checks.

Notes:

- PIT is non-negotiable when upstream overwrites data.
- Data map + monitoring are Stage 1 because replay depends on them.
- Redis connectors target the Redis protocol; Dragonfly is a drop-in option.

______________________________________________________________________

## Stage evidence (examples)

| Stage | Example(s)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | Notes                                                               |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------- |
| 0     | [`examples/data_ingestion/rdbms_connector.py`](../../../examples/data_ingestion/rdbms_connector.py), [`examples/data_fusion/multi_sink.py`](../../../examples/data_fusion/multi_sink.py), [`examples/data_ingestion/hybrid_storage.py`](../../../examples/data_ingestion/hybrid_storage.py), [`examples/data_ingestion/object_store.py`](../../../examples/data_ingestion/object_store.py), [`examples/data_ingestion/redis_snapshot.py`](../../../examples/data_ingestion/redis_snapshot.py), [`examples/data_ingestion/memmap_storage.py`](../../../examples/data_ingestion/memmap_storage.py) | Batch ETL + multi-sink + object store + redis snapshot + memmap IO  |
| 1     | [`examples/cdc_and_pit/cdc_to_pit.py`](../../../examples/cdc_and_pit/cdc_to_pit.py), [`examples/cdc_and_pit/binlog_realtime.py`](../../../examples/cdc_and_pit/binlog_realtime.py), [`examples/advanced_production/monitoring.py`](../../../examples/advanced_production/monitoring.py)                                                                                                                                                                                                                                                                                                          | CDC/PIT + monitoring + data map                                     |
| 2     | [`examples/advanced_production/governance.py`](../../../examples/advanced_production/governance.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | Catalog + lineage + OpenLineage payload                             |
| 3     | [`examples/advanced_production/streaming.py`](../../../examples/advanced_production/streaming.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | Streaming trigger + PIT parity (micro-batch)                        |
| 4     | [`examples/advanced_production/compliance.py`](../../../examples/advanced_production/compliance.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | RBAC/ABAC + redaction + cost guardrails                             |
| 5     | [`examples/advanced_production/feature_store.py`](../../../examples/advanced_production/feature_store.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | Training snapshot -> features -> online publish -> training dataset |

______________________________________________________________________

## Evidence bundle (execution)

- Batch runner: [RUN-21](../reference/runbook-registry.md) in
  [Runbook Registry](../reference/runbook-registry.md)
- Smoke tests: [`tests/integration/data_platform/test_data_platform_examples.py`](../../../tests/integration/data_platform/test_data_platform_examples.py) (stage0-5 + CDC/PIT
  \+ binlog)
- Optional E2E: [`examples/quant_scenarios/daily_factor_pipeline.py`](../../../examples/quant_scenarios/daily_factor_pipeline.py) +
  [`tests/e2e/data_platform/test_quant_daily_e2e.py::test_quant_daily_e2e_example`](../../../tests/e2e/data_platform/test_quant_daily_e2e.py)
- Local run evidence (examples + e2e snapshot):
  `var/evidence/run_20260209_daily_snapshot_v6/examples/data-platform-examples.log`
- Snapshot evidence (policy + golden path + examples/e2e):
  `var/evidence/run_20260209_daily_snapshot_v6/daily-snapshot.log`

______________________________________________________________________

## Where to go next

- Start with [Data Platform - Overview](data-platform-overview.md) for principles and architecture.
- Go to [Data Platform - DSL Core](dsl.md) for the DSL contract.
- Use [Data Platform - Orchestration Adapters](adapters.md) for adapter parity.
- See [Data Platform - Metadata Policy](metadata-policy.md) for registry/lint order.
- Refer to [Data Platform - Governance and Observability](governance-observability.md) for
  governance and
  lineage.
- Use [Data Platform - PIT and CDC - Operations and
  Recovery](pit-cdc.md#data-platform---pit-and-cdc---operations-and-recovery) for PIT
  recovery.
- For BI consumption and semantic models, use [Data Platform - BI and
  Consumption](bi-consumption.md).

**Continued**:

- For streaming, ML features, APIs, and integration choices, see
  [Data Platform - Streaming and Real-time](streaming-realtime.md),
  [Data Platform - Feature Store and ML](feature-store-ml.md),
  [Data Platform - Data APIs and Sharing](data-apis-sharing.md), and
  [Data Platform - Integration Recommendations](integration-recommendations.md).
