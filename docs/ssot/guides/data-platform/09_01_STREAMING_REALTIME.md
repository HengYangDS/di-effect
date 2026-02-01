# Data Platform - Streaming and Real-time

Part of the Data Platform guide. Index: [README.md](README.md)</br>
Back: [../README.md](../README.md)</br>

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

## Minimal Contract

> **Goal**: Keep streaming metadata consistent with batch contracts.

| Metadata key           | Purpose                        | Example             |
| ---------------------- | ------------------------------ | ------------------- |
| `trigger.type`         | run trigger                    | `event`             |
| `trigger.source`       | event source                   | `kafka`             |
| `trigger.event`        | event identity                 | `topic://orders`    |
| `checkpoint.store.type`| stream checkpoint backend      | `redis`             |
| `checkpoint.key`       | consumer checkpoint key        | `orders:offset`     |
| `obs.freshness_sla_s`  | latency SLO (seconds)          | `60`                |
| `backfill.late_policy` | late data handling             | `quarantine`        |

Notes:

- Keep offsets and watermarks in external stores.
- `trigger.*` is sufficient for event-driven orchestration.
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
      checkpoint.store.type: redis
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
| PIT fallback       | backfill path for correctness       | replay succeeds       |

## Operational Guardrails

- Enforce idempotency for streaming sinks.
- Always emit lineage and quality signals.
- Keep a PIT backfill path for correctness recovery.
- Define retry budgets to avoid backpressure cascades.

## What This Guide Does Not Redesign

- Stream processors, broker semantics, or delivery guarantees.
- Vendor-specific ingestion APIs or consumer SDKs.

---
