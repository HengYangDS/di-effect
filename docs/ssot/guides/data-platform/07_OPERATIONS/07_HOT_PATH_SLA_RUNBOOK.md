# Data Platform - Operations Runbook - Hot Path SLA (5s)

- **Index**: [../README.md](../README.md)
- **Section Index**: [README.md](README.md)
- **Back**: [../../README.md](../../README.md)
- **Spec/Plan/Runner**: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-02-10
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

---

## Contents

- [Scope](#scope)
- [SLOs and Budget](#slos-and-budget)
- [Signals and Dashboards](#signals-and-dashboards)
- [Alert Tiering](#alert-tiering)
- [Consumer SLO Mapping](#consumer-slo-mapping)
- [Degradation Ladder](#degradation-ladder)
- [Backfill and Reconcile](#backfill-and-reconcile)
- [Failover and Resilience](#failover-and-resilience)
- [Daily Checklist](#daily-checklist)
- [Ownership and On-Call](#ownership-and-on-call)
- [Related References](#related-references)

## Scope

> **Goal**: Define the centralized hot path SLA runbook for quant workloads.

Applies to:

- L1 centralized hot path (tick/quote/snapshot + minute bars).
- Central backhaul from colo feeds (L0 is out of scope).
- Multi-tenant production workloads (research, trading, risk, reporting).

Does not cover:

- L0 colo ultra-low latency systems.
- L3 batch-only datasets (covered in PIT/CDC operations docs).

## SLOs and Budget

> **Goal**: Fix the SLA and enforce a strict latency budget.

SLO targets:

| Dataset | SLA target | Notes |
| --- | --- | --- |
| tick/quote/snapshot | <= 5s end-to-end | event_time -> publish |
| minute_base v0 | <= 5s after minute end | strict publish window |
| minute_patch | <= 60s after late event | patch is append-only |
| L2 intraday enrich | <= 5 min | may patch L1 outputs |
| L3 finalize | T+0/T+1 | PIT correctness gate |

Budget allocation (example):

- ingest <= 1s
- normalize + dedupe <= 1s
- aggregate + write <= 2s
- publish <= 1s

Notes:

- If any stage exceeds budget for 3 consecutive windows, trigger degradation.
- L3 finalization can lag without violating L1 SLA.

## Signals and Dashboards

> **Goal**: Monitor the hot path with a minimal, actionable signal set.

Latency and freshness:

- `hot.e2e_latency_ms` (p95, p99)
- `hot.minute_publish_delay_ms`
- `stream.watermark_lag_ms`
- `stream.ingest_lag_ms`

Throughput and backpressure:

- `hot.events_per_s`
- `stream.backpressure_ratio`
- `ddb.write_rows_s`

Reliability:

- `hot.publish_error_rate`
- `patch.backlog_rows`
- `patch.max_version_gap`

Dashboards:

- Hot path SLA (latency + freshness).
- Patch backlog and late-event rate.
- DolphinDB write health (latency, failures).
- Consumer lag (Kafka/Redis offsets).

## Alert Tiering

> **Goal**: Keep paging aligned to business impact.

| Severity | Trigger | Action | Owner |
| --- | --- | --- | --- |
| P1 | `hot.e2e_latency_ms` p99 > 5000 for 3 windows | page + degrade | ops + platform |
| P1 | `hot.publish_error_rate` > 1% for 2 windows | page + failover | ops |
| P2 | `stream.watermark_lag_ms` > 3000 for 5 windows | ticket + tune | platform |
| P2 | `patch.backlog_rows` > threshold | ticket + batch patch | data eng |
| P3 | `stream.backpressure_ratio` > 1.0 for 10 min | notify + rebalance | ops |

Notes:

- Always include `release.version` and `ownership.team` in alert payloads.
- Suppress duplicates within a 10-15 min debounce window.

## Consumer SLO Mapping

> **Goal**: Tie consumer expectations to tiered alert thresholds.

Consumer to tier:

| Consumer | Tier | Primary signals |
| --- | --- | --- |
| Live trading | Gold | `hot.e2e_latency_ms`, `hot.publish_error_rate` |
| Risk | Gold | `hot.minute_publish_delay_ms`, `patch.backlog_rows` |
| Research (analysis) | Silver | `hot.e2e_latency_ms`, `stream.watermark_lag_ms` |
| Mining | Silver | `patch.backlog_rows`, `stream.backpressure_ratio` |
| Reporting | Bronze | `hot.publish_error_rate`, `patch.backlog_rows` |

Tier thresholds (defaults):

| Tier | P99 e2e latency | Publish error rate | Patch backlog | Action |
| --- | --- | --- | --- | --- |
| Gold | > 5s for 3 windows | > 1% for 2 windows | > 100k rows | page + degrade |
| Silver | > 15s for 5 windows | > 2% for 3 windows | > 300k rows | ticket + tune |
| Bronze | > 60s for 10 windows | > 5% for 5 windows | > 1M rows | notify |

Notes:

- `catalog.tier` selects the default thresholds.
- Override per dataset when business impact is higher or lower.

## Degradation Ladder

> **Goal**: Preserve the 5s SLA by reducing hot path work.

Ordered actions:

1) Drop heavy metrics from L1 (keep OHLCV only).
2) Increase watermark for late-event handling.
3) Batch patch writes (reduce patch frequency).
4) Defer L2 enrich and non-critical joins.
5) Trigger L3 backfill and reconcile.

Rules:

- Record each degradation action in the audit sink.
- Roll back degradations only after 3 clean windows.

## Backfill and Reconcile

> **Goal**: Recover correctness without breaking L1 SLA.

Trigger conditions:

- patch backlog exceeds threshold for N windows.
- `quality.pass=false` on hot path outputs.
- late-event volume exceeds the designed patch capacity.

Procedure (minimal):

1) Freeze patch writes for the affected window.
2) Recompute minute bars from tick/quote source for the window.
3) Write patch rows with incremented `patch_version`.
4) Validate `quality.pass` and PIT invariants.
5) Resume patch and update the data map status.

Notes:

- Keep backfill windows small and deterministic.
- Use PIT as the final authority for audit.

## Failover and Resilience

> **Goal**: Avoid single points of failure on the hot path.

Ingestion:

- Multi-source fallback (primary feed + backup transport).
- Consumer groups with N+1 capacity.

Storage:

- DolphinDB cluster redundancy and write retries.
- Raw hot feed archived to object storage for replay.

Orchestration:

- Dagster handles hot path streaming.
- Airflow handles scheduled backfill and reconciliation.

## Daily Checklist

> **Goal**: Keep operations predictable across trading days.

Pre-market:

- Verify ingestion health and offset movement.
- Check DolphinDB cluster capacity and write latency.
- Confirm hot path SLA dashboard is green.

Intraday:

- Watch p99 latency, watermark lag, and patch backlog.
- Apply degradation ladder when needed.
- Keep incident log updated for SLA violations.

Post-market:

- Run backfill for late-event windows.
- Validate PIT checks and data map status.
- Archive hot data per retention policy.

## Ownership and On-Call

> **Goal**: Make responsibilities explicit.

Ownership:

- Platform: hot path runtime, policy enforcement, SLA dashboards.
- Data engineering: ingestion pipelines, DolphinDB schemas, backfill.
- Infra/ops: cluster health, network, storage, on-call.
- Research/analysis: data product validation and quality acceptance.

On-call:

- Shared rotation during trading hours.
- P1 pages: ops + platform; P2: data engineering; P3: owner.

## Related References

- [09_STREAMING_REALTIME.md](../09_STREAMING_REALTIME.md) - streaming and real-time
- [05_PIT_CDC/02_OPERATIONS_RECOVERY.md](../05_PIT_CDC/02_OPERATIONS_RECOVERY.md) - PIT recovery
- [04_RELIABILITY_INTEGRATION.md](04_RELIABILITY_INTEGRATION.md) - reliability integration
- [tools/dagster/flows/repo.py](../../../../tools/dagster/flows/repo.py) - hot path L1 skeleton job
- [tools/airflow/dags/hot_path_reconcile_dag.py](../../../../tools/airflow/dags/hot_path_reconcile_dag.py) - L3 reconcile + PIT finalize DAG
