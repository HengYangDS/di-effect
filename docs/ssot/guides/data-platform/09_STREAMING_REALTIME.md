# Data Platform - Streaming and Real-time

- **Index**: [README.md](README.md)
- **Back**: [../README.md](../README.md)
- **Spec/Plan/Runner**: [13_SPEC_PLAN_RUNNER.md](13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-02-10
- **Reference map**: [00_INTRO/02_OVERVIEW.md](00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

---

## Contents

- [Scope and Principles](#scope-and-principles)
- [Minimal Contract](#minimal-contract)
- [Integration Patterns](#integration-patterns)
- [Adapter Deliverables (Minimum)](#adapter-deliverables-minimum)
- [Operational Guardrails](#operational-guardrails)
- [What This Guide Does Not Redesign](#what-this-guide-does-not-redesign)

## Scope and Principles

> **Goal**: Support streaming pipelines without expanding core semantics.

Key takeaways:

- Event-driven execution uses existing `trigger.*`, `source.*`, `sink.*`, and `checkpoint.*`.
- Streaming is an adapter concern; core remains sync/async neutral.
- PIT + backfill remain the safety net for replay and correction.
- Streaming pipelines reuse the same Spec -> Plan -> Run substrate.

## Minimal Contract

> **Goal**: Keep streaming metadata consistent with batch contracts.

| Metadata key           | Purpose                        | Example             |
| ---------------------- | ------------------------------ | ------------------- |
| `trigger.type`         | run trigger                    | `event`             |
| `trigger.source`       | event source                   | `kafka`             |
| `trigger.event`        | event identity                 | `topic://orders`    |
| `checkpoint.store.type`| stream checkpoint backend      | `redis`             |
| `checkpoint.store.uri` | checkpoint store URI           | `redis://checkpoint:6379/0` |
| `checkpoint.key`       | consumer checkpoint key        | `orders:offset`     |
| `obs.freshness_sla_s`  | latency SLO (seconds)          | `60`                |
| `backfill.late_policy` | late data handling             | `quarantine`        |

Notes:

- Keep offsets and watermarks in external stores.
- Redis store types include Redis-protocol engines (for example, Dragonfly);
  keep `checkpoint.store.type` as `redis` for portability.
- `trigger.*` is sufficient for event-driven orchestration.
- For Kafka sources, set `source.params` (bootstrap servers, topics) or `source.uri`.
- Policy keys follow the policy registry SSOT; see 02_01_METADATA_POLICY and Appendix A.

## Integration Patterns

| Pattern                     | Description                                   | When to use                     |
| --------------------------- | --------------------------------------------- | ------------------------------- |
| CDC stream ingestion        | CDC -> stream processor -> sink               | near real-time sync             |
| Event-triggered pipelines   | events trigger batch-like steps               | lightweight event workflows     |
| Dual-path batch + streaming | stream for freshness, batch for correctness   | strict consistency + low latency|

Minimal example (event-driven step):

```yaml
pipeline:
  metadata:
    trigger.type: event
    trigger.source: kafka
    trigger.event: topic://orders
    obs.freshness_sla_s: 60
steps:
  - name: ingest_orders
    metadata:
      source.type: kafka
      source.params:
        bootstrap_servers: localhost:9092
        topics: [orders]
      checkpoint.store.type: redis
      checkpoint.store.uri: redis://localhost:6379/0
      checkpoint.key: orders:offset
```

## Adapter Deliverables (Minimum)

> **Goal**: Make streaming integrations operational with minimal artifacts.

| Deliverable        | Description                         | Verification signal   |
| ------------------ | ----------------------------------- | --------------------- |
| Source connector   | stream source connector + auth      | offsets advance       |
| Checkpoint store   | offset/watermark persistence        | checkpoint resumes    |
| Lineage + catalog  | dataset ids + lineage emit          | lineage graph updates |
| Latency metrics    | freshness + lag signals             | SLO dashboard green   |
| Backpressure       | batch size vs capacity ratio        | backpressure ratio OK |
| PIT fallback       | backfill path for correctness       | replay succeeds       |

Helper APIs:

- `di_effect_data.streaming.read_kafka_source`: micro-batch read using `source.params` + `source.uri`.
- `di_effect_data.streaming.register_kafka_io`: register Kafka source in `IOManager`.
- `di_effect_data.streaming.kafka_source_step`: low-code step spec builder for Kafka ingestion.

## Operational Guardrails

- Enforce idempotency for streaming sinks.
- Always emit lineage and quality signals.
- Keep a PIT backfill path for correctness recovery.
- Define retry budgets to avoid backpressure cascades.
- Track `stream.backpressure_ratio` and alert when sustained > 1.0.

## Evidence Bundle

- Example file: `examples/data_platform/stages/stage3_streaming_poc.py`
- Smoke test: `tests/integration/examples/test_data_platform_examples.py::test_stage3_streaming_example`
- Optional: set `DI_EFFECT_IT_KAFKA_BOOTSTRAP` to read real Kafka events; otherwise sample events are used.

## What This Guide Does Not Redesign

- Stream processors, broker semantics, or delivery guarantees.
- Vendor-specific ingestion APIs or consumer SDKs.
