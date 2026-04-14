---
Status: stable
Date: 2026-04-14
---

# Performance and Cost: Performance and Replay

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-04.01 Serving Performance and Query Acceleration

Goal: pull hot queries out of analytical paths and stabilize P95/P99.

- Pre-aggregate: minute/daily tables as serving base.
- Hot cache: memory tables or local compute caches.
- Template queries with fixed `date+sym` filters and field pruning.
- Separate wide tables for offline analytics and narrow tables for realtime.

Validation metrics:

- P95 latency, cache hit rate, hot partition ratio.

---

## GOV-04.02 Large-Scale Replay and Backtest Acceleration

Goal: run replays without impacting hot paths.

- Shard by `date`/`sym` with batch pool isolation.
- Use replay to drive streaming engines for batch/stream parity.
- Track `run_id` and `checkpoint` to support resume.
- Feed outputs into quality and PIT reconciliation.