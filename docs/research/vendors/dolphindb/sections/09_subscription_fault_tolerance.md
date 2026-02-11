# 09 Ops Foundation: Subscription Fault Tolerance

## 9.2 Subscription and Fault Tolerance

### Subscription strategy

- Use explicit `actionName` for repeatable subscriptions and recovery.
- Prefer batch mode (`msgAsTable=true`) to reduce callback overhead.
- Decouple subscription handlers from storage writes to avoid blocking.

### Idempotency and dedup

- Use `seq`/`trade_id`/`order_id` as idempotent keys.
- Dedup or upsert before writing in critical paths.

### Recovery

- Persist last processed `ts/seq` and replay from the offset on restart.
- Route delayed or out-of-order data into patch paths.

### Monitoring

- Use `getStreamingStat` for backlog and throughput.
- Alert on lag thresholds to prevent backlog runaway.
