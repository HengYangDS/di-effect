# Data Platform - Fast Read

- **Index**: [README.md](../README.md)
- **Back**: [../README.md](../README.md)
- **Spec/Plan/Runner**: [13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-02-10
- **Reference map**: [00_INTRO/02_OVERVIEW.md](02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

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

```text
DSL (PipelineSpec) -> Adapter export -> Orchestrator schedule -> Injector run -> IO/Quality/Lineage hooks
```

Minimum contracts:

- `inputs/outputs` define lineage.
- `release.version` pins pipeline releases; script registry hashes (`script.hash`) pin script artifacts.
- `resource.*` controls concurrency/resources.
- `quality.*` gates promotion.

Notes:

- Policy keys follow the policy registry SSOT; see [02_METADATA_POLICY.md](../02_METADATA_POLICY.md) and Appendix A.
- Signals such as `quality.pass` are emitted by adapters, not metadata keys.

______________________________________________________________________

## Cross-scenario substrate

> **Goal**: Show the shared core for data, ML, research, BI, and AI.

Key takeaways:

- One runtime: Result/Effect/Computation stay unchanged.
- One policy plane: metadata keys and validation rules are shared.
- One adapter contract: exports preserve determinism and Result boundaries.

See [00_INTRO/02_OVERVIEW.md](02_OVERVIEW.md) for the full convergence map.

______________________________________________________________________

## Priority roadmap (batch-first, PIT required)

1. **Stage 0: Batch functional closure**: SQL/script ingestion, batch reads (RDBMS/MySQL primary, Redis/FTP/S3/OSS/files), DolphinDB sink, multi-sink fanout, CSV/Parquet/Arrow exports, minimal quality checks.
1. **Stage 1: CDC + PIT reliability**: CDC normalize + PIT merge (SCD2/zipper), idempotent merges, replay/backfill, data map snapshot, monitoring baseline (MySQL binlog/redo CDC first).
1. **Stage 2: Governance + consumption**: catalog/lineage, BI consumption, data map UI/search.
1. **Stage 3: Streaming extension**: Kafka/CDC streaming inputs and PIT parity.
1. **Stage 4: Compliance + cost**: RBAC/ABAC, redaction, audit retention, cost budgets.
1. **Stage 5: Feature store + ML readiness**: training snapshots, feature engineering, online feature publish, training dataset generation, quality checks.

Notes:

- PIT is non-negotiable when upstream overwrites data.
- Data map + monitoring are Stage 1 because replay depends on them.
- Redis connectors target the Redis protocol; Dragonfly is a drop-in option.

______________________________________________________________________

## Stage evidence (examples)

| Stage | Example(s)                                                                                                                                                                                                                                                           | Notes                                                               |
| ----- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| 0     | `examples/data_ingestion/rdbms_connector.py`, `examples/data_fusion/multi_sink.py`, `examples/data_ingestion/hybrid_storage.py`, `examples/data_ingestion/object_store.py`, `examples/data_ingestion/redis_snapshot.py`, `examples/data_ingestion/memmap_storage.py` | Batch ETL + multi-sink + object store + redis snapshot + memmap IO  |
| 1     | `examples/cdc_and_pit/cdc_to_pit.py`, `examples/cdc_and_pit/binlog_realtime.py`, `examples/advanced_production/monitoring.py`                                                                                                                                        | CDC/PIT + monitoring + data map                                     |
| 2     | `examples/advanced_production/governance.py`                                                                                                                                                                                                                         | Catalog + lineage + OpenLineage payload                             |
| 3     | `examples/advanced_production/streaming.py`                                                                                                                                                                                                                          | Streaming trigger + PIT parity (micro-batch)                        |
| 4     | `examples/advanced_production/compliance.py`                                                                                                                                                                                                                         | RBAC/ABAC + redaction + cost guardrails                             |
| 5     | `examples/advanced_production/feature_store.py`                                                                                                                                                                                                                      | Training snapshot -> features -> online publish -> training dataset |

______________________________________________________________________

## Evidence bundle (execution)

- Batch runner: RUN-21 in [05_RUNBOOK_REGISTRY.md](../../reference/05_RUNBOOK_REGISTRY.md)
- Smoke tests: `tests/integration/data_platform/test_data_platform_examples.py` (stage0-5 + CDC/PIT + binlog)
- Optional E2E: `examples/quant_scenarios/daily_factor_pipeline.py` + `tests/e2e/data_platform/test_quant_daily_e2e.py::test_quant_daily_e2e_example`
- Local run evidence (examples + e2e snapshot): `var/evidence/run_20260209_daily_snapshot_v6/examples/data-platform-examples.log`
- Snapshot evidence (policy + golden path + examples/e2e): `var/evidence/run_20260209_daily_snapshot_v6/daily-snapshot.log`

______________________________________________________________________

## Where to go next

- Start with [00_INTRO/02_OVERVIEW.md](02_OVERVIEW.md) for principles and architecture.
- Go to [01_DSL.md](../01_DSL.md) for the DSL contract.
- Use [03_ADAPTERS.md](../03_ADAPTERS.md) for adapter parity.
- See [02_METADATA_POLICY.md](../02_METADATA_POLICY.md) for registry/lint order.
- Refer to [06_GOVERNANCE_OBSERVABILITY.md](../06_GOVERNANCE_OBSERVABILITY.md) for governance and lineage.
- Use [05_PIT_CDC/02_OPERATIONS_RECOVERY.md](../05_PIT_CDC/02_OPERATIONS_RECOVERY.md) for PIT recovery.
- For BI consumption and semantic models, use [08_BI_CONSUMPTION.md](../08_BI_CONSUMPTION.md).

**Continued**:

- For streaming, ML features, APIs, and integration choices, see [09_STREAMING_REALTIME.md](../09_STREAMING_REALTIME.md), [10_FEATURE_STORE_ML.md](../10_FEATURE_STORE_ML.md), [11_DATA_APIS_SHARING.md](../11_DATA_APIS_SHARING.md), and [12_INTEGRATION_RECOMMENDATIONS.md](../12_INTEGRATION_RECOMMENDATIONS.md).
