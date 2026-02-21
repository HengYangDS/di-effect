# Data Platform - Connectors and IO - Schema and Checkpoint

- **Index**: [../README.md](../README.md)
- **Section Index**: [README.md](README.md)
- **Back**: [../../README.md](../../README.md)
- **Spec/Plan/Runner**: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-02-08
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## Contents

- [Polars/Arrow Schema Alignment](#polarsarrow-schema-alignment)
- [Distributed Resource Isolation - Dask/Ray](#distributed-resource-isolation---daskray)
- [Distributed Checkpoint and Replay](#distributed-checkpoint-and-replay)
- [Multi-source Failover and Degradation (Minimal)](#multi-source-failover-and-degradation-minimal)
- [Candidate Source Consistency Checks (Minimal)](#candidate-source-consistency-checks-minimal)
- [Fusion Diff Template (Minimal)](#fusion-diff-template-minimal)

______________________________________________________________________

## Polars/Arrow Schema Alignment

> **Goal**: Keep schema contracts consistent across DataFrame and Arrow.

Key takeaways:

- `schema.*` declares contracts; Arrow validates on write.
- Compatibility checks live in CI and metadata.
- IO managers enforce schema at boundaries.

| Contract               | Enforcement       | Notes              |
| ---------------------- | ----------------- | ------------------ |
| `schema.*`             | validate on write | use Arrow schema   |
| `schema.compatibility` | CI gate           | backward/forward   |
| `schema.registry`      | adapter           | publish on release |

Notes:

- Polars can export Arrow tables.
- IO managers validate schema before writing.

______________________________________________________________________

## Schema Checkpoint Helper (Minimal)

> **Goal**: Persist a lightweight, deterministic schema snapshot for replay and gating.

Key takeaways:

- Use `di_effect_dataeng.schema_checkpoint.build_schema_checkpoint` to snapshot columns + hash.
- Use `validate_schema_checkpoint` for compatibility gates at read/write time.

Minimal usage (Python):

```python
from di_effect_dataeng.schema_checkpoint import build_schema_checkpoint
from di_effect_dataeng.schema_checkpoint import validate_schema_checkpoint

checkpoint = build_schema_checkpoint(frame, name='orders', version='v1')
validate_schema_checkpoint(frame, checkpoint)
```

Notes:

- Store the checkpoint in your schema registry or audit sink.
- Use `schema.*` metadata as the policy surface; checkpoints are operational evidence.

______________________________________________________________________

## Distributed Resource Isolation - Dask/Ray

> **Goal**: Prevent shared-cluster contention and ensure predictable capacity.

Key takeaways:

- Resource metadata maps directly to Dask/Ray limits.
- Isolation is a policy decision, not a runtime default.
- Placement groups/queues prevent noisy-neighbor issues.

| Resource    | Control                        | Mapping                                          |
| ----------- | ------------------------------ | ------------------------------------------------ |
| CPU/GPU     | `resource.cpu`, `resource.gpu` | Dask worker resources, Ray `num_cpus`/`num_gpus` |
| Memory      | `resource.memory_mb`           | Dask worker limits, Ray `memory`                 |
| Concurrency | `resource.concurrency`         | Dask queues, Ray placement groups                |
| Queue       | `resource.queue`               | Dask cluster name, Ray namespace                 |

Notes:

- Use placement groups for gang scheduling.
- Keep pool config in providers.
- Avoid per-step cluster spin-up unless required.

______________________________________________________________________

## Distributed Checkpoint and Replay

> **Goal**: Resume safely across distributed steps.

Key takeaways:

- Checkpoints are written after durable writes.
- Stores are external and pluggable.
- Replay uses `backfill.*` and idempotent sinks.

| Scope | Checkpoint               | Store                   |
| ----- | ------------------------ | ----------------------- |
| Dask  | partition offset         | Redis/PostgreSQL        |
| Ray   | object ref or dataset id | object store + registry |
| IO    | sink watermark           | target database         |

Notes:

- Use `checkpoint.*` metadata.
- Checkpoints are written after durable writes.
- Replay uses `backfill.*` and idempotent sinks.
- Redis store types include Redis-protocol engines (for example, Dragonfly);
  keep `checkpoint.store.type` as `redis` for portability.

______________________________________________________________________

## Multi-source Failover and Degradation (Minimal)

> **Goal**: Keep ingestion resilient without inflating the DSL.

Key takeaways:

- Multi-source fusion is explicit: ingest each source, then reconcile in a merge step.
- Failover is adapter-owned via ordered candidates.
- Degradation is bounded and auditable (last-success within a staleness window).

Minimal metadata:

| Key                              | Purpose                           | Example                                      |
| -------------------------------- | --------------------------------- | -------------------------------------------- |
| `source.candidates`              | ordered fallback sources          | `['s3://raw/orders', 'ftp://backup/orders']` |
| `source.failover.mode`           | failover behavior                 | `auto`                                       |
| `source.degrade.policy`          | all-candidates-fail behavior      | `last_success`                               |
| `source.degrade.max_staleness_s` | max staleness for degraded output | `86400`                                      |

Notes:

- When `source.candidates` is set, `source.uri` is treated as primary.
- `source.failover.mode=auto` switches to the next healthy candidate; `manual` blocks and alerts.
- `source.degrade.policy=last_success` uses the last successful snapshot or cached dataset if within `source.degrade.max_staleness_s`; `stop` fails fast.
- Degraded runs must be recorded in the audit sink with the chosen fallback source.

Failover flow (swimlane, minimal):

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 30, "rankSpacing": 36, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Primary["Primary Source"]
 direction LR
 P1["Primary Read"]
 end
 subgraph Adapter["Adapter"]
 direction LR
 H["Health Check"]
 F{Failover}
 D["Degrade (Last OK)"]
 O["Output Dataset"]
 end
 subgraph Fallback["Fallback Source"]
 direction LR
 S1["Fallback Read"]
 end
 subgraph Audit["Audit"]
 direction LR
 A["Audit Event"]
 end

 P1 --> H
 H -->|ok| O --> A
 H -->|fail| F
 F -->|use fallback| S1 --> O
 F -->|none healthy| D --> O
```

Fusion pattern (minimal):

- Extract each source into its own dataset.
- Reconcile with a deterministic merge step (priority order, idempotent sink).
- Emit lineage to all inputs and the merged output.

______________________________________________________________________

## Candidate Source Consistency Checks (Minimal)

> **Goal**: Ensure primary and backup sources are safe to fuse.

Checklist (minimal):

| Check area           | Rule                                       | Evidence                 |
| -------------------- | ------------------------------------------ | ------------------------ |
| Schema compatibility | same `schema.name` + compatible version    | schema registry record   |
| Key uniqueness       | `backfill.dedup_key` stable across sources | dedup sample report      |
| Watermark alignment  | same `partition.key`/granularity           | partition stats          |
| Freshness parity     | lag difference within tolerance            | `data.freshness.s` delta |
| Volume bounds        | within `obs.volume.min/max`                | row count checks         |
| Transform parity     | identical business rules                   | checksum or diff report  |

Notes:

- If schema differs, use a normalization step before merge.
- Fail the merge if key or watermark alignment cannot be guaranteed.
- Use [05_FUSION_ACCEPTANCE_CASES.md](05_FUSION_ACCEPTANCE_CASES.md) for example evidence bundles.

______________________________________________________________________

## Fusion Diff Template (Minimal)

> **Goal**: Provide a short, repeatable validation template for multi-source merges.

Template (minimal):

| Check           | Method                     | Pass criteria               | Action if fail |
| --------------- | -------------------------- | --------------------------- | -------------- |
| Schema drift    | compare schemas/compat     | compatible versions         | block merge    |
| Row count delta | counts by partition        | within `obs.volume.min/max` | quarantine     |
| Checksum delta  | hash by partition          | match or within tolerance   | replay window  |
| Freshness delta | `data.freshness.s` compare | delta \<= tolerance         | degrade/alert  |

Notes:

- Store diff results in the audit sink and attach to the merge run.
