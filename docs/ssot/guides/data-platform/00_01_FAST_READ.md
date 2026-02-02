# Data Platform - Fast Read

Part of the Data Platform guide. Index: [README.md](README.md)</br>
Back: [../README.md](../README.md)</br>

---

## Contents

- [What this guide is](#what-this-guide-is)
- [Core idea in 6 lines](#core-idea-in-6-lines)
- [Minimal flow](#minimal-flow)
- [Priority roadmap (batch-first, PIT required)](#priority-roadmap-batch-first-pit-required)
- [Where to go next](#where-to-go-next)

## What this guide is

> **Goal**: Provide a one-page orientation without adding new rules.

Key takeaways:

- Core stays small; integrations live in adapters/extensions.
- Code-as-config is default; policy lives in metadata.
- Orchestrators schedule; Injector runs; adapters map.

## Core idea in 6 lines

1) Define pipeline structure in code (DSL).
2) Keep scripts in files; reference by id/path.
3) Attach policy metadata to steps and pipeline.
4) Export to orchestrators via adapters (deterministic).
5) Runtime context is normalized; Result semantics are preserved.
6) Governance + observability are metadata-driven and adapter-emitted.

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

- Policy keys follow the policy registry SSOT; see [02_01_METADATA_POLICY.md](02_01_METADATA_POLICY.md) and Appendix A.
- Signals such as `quality.pass` are emitted by adapters, not metadata keys.

## Priority roadmap (batch-first, PIT required)

1) **Stage 0: Batch functional closure**: SQL/script ingestion, batch reads (RDBMS/MySQL primary, Redis/FTP/S3/OSS/files), DolphinDB sink, multi-sink fanout, CSV/Parquet/Arrow exports, minimal quality checks.
2) **Stage 1: CDC + PIT reliability**: CDC normalize + PIT merge (SCD2/zipper), idempotent merges, replay/backfill, data map snapshot, monitoring baseline (MySQL binlog/redo CDC first).
3) **Stage 2: Governance + consumption**: catalog/lineage, BI consumption, data map UI/search.
4) **Stage 3: Streaming extension**: Kafka/CDC streaming inputs and PIT parity.
5) **Stage 4: Compliance + cost**: RBAC/ABAC, redaction, audit retention, cost budgets.

Notes:
- PIT is non-negotiable when upstream overwrites data.
- Data map + monitoring are Stage 1 because replay depends on them.

## Where to go next

- Start with [00_02_OVERVIEW.md](00_02_OVERVIEW.md) for principles and architecture.
- Go to [01_01_DSL.md](01_01_DSL.md) for the DSL contract.
- Use [03_01_ADAPTERS.md](03_01_ADAPTERS.md) for adapter parity.
- See [02_01_METADATA_POLICY.md](02_01_METADATA_POLICY.md) for registry/lint order.
- Refer to [06_01_GOVERNANCE_OBSERVABILITY.md](06_01_GOVERNANCE_OBSERVABILITY.md) for governance and lineage.
- Use [05_PIT_CDC/05_02_OPERATIONS_RECOVERY.md](05_PIT_CDC/05_02_OPERATIONS_RECOVERY.md) for PIT recovery.
- For BI consumption and semantic models, use [08_01_BI_CONSUMPTION.md](08_01_BI_CONSUMPTION.md).

**Continued**:
- For streaming, ML features, APIs, and integration choices, see [09_01_STREAMING_REALTIME.md](09_01_STREAMING_REALTIME.md), [10_01_FEATURE_STORE_ML.md](10_01_FEATURE_STORE_ML.md), [11_01_DATA_APIS_SHARING.md](11_01_DATA_APIS_SHARING.md), and [12_01_INTEGRATION_RECOMMENDATIONS.md](12_01_INTEGRATION_RECOMMENDATIONS.md).

---
