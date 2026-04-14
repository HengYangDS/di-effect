---
Status: stable
Date: 2026-04-14
---

# Ops Foundation: Subscription Fault Tolerance

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-09.02 Subscription and Fault Tolerance

### DDB-09.02.01 Subscription strategy

- Use explicit `actionName` for repeatable subscriptions and recovery.
- Prefer batch mode (`msgAsTable=true`) to reduce callback overhead.
- Decouple subscription handlers from storage writes to avoid blocking.

### DDB-09.02.02 Idempotency and dedup

- Use `seq`/`trade_id`/`order_id` as idempotent keys.
- Dedup or upsert before writing in critical paths.

### DDB-09.02.03 Recovery

- Persist last processed `ts/seq` and replay from the offset on restart.
- Route delayed or out-of-order data into patch paths.

### DDB-09.02.04 Monitoring

- Use `getStreamingStat` for backlog and throughput.
- Alert on lag thresholds to prevent backlog runaway.