# 09 Ops Foundation: Subscription Fault Tolerance

## 9.2 Subscription and Fault Tolerance

### 9.2.1 Subscription strategy

- Use explicit `actionName` for repeatable subscriptions and recovery.
- Prefer batch mode (`msgAsTable=true`) to reduce callback overhead.
- Decouple subscription handlers from storage writes to avoid blocking.

### 9.2.2 Idempotency and dedup

- Use `seq`/`trade_id`/`order_id` as idempotent keys.
- Dedup or upsert before writing in critical paths.

### 9.2.3 Recovery

- Persist last processed `ts/seq` and replay from the offset on restart.
- Route delayed or out-of-order data into patch paths.

### 9.2.4 Monitoring

- Use `getStreamingStat` for backlog and throughput.
- Alert on lag thresholds to prevent backlog runaway.
