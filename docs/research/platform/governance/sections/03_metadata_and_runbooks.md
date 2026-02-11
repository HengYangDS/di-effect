# 03 Metadata and Runbooks

## 3.1 Data Map Health Score Template

L1 core indicator weights:

| Metric | Weight | Scoring |
| --- | --- | --- |
| e2e_latency_p99 | 0.35 | proportional penalty above threshold |
| freshness_s | 0.25 | proportional penalty above threshold |
| patch_backlog_rows | 0.15 | proportional penalty above threshold |
| quality_pass | 0.15 | fail deducts 30 |
| pit_gap_count | 0.10 | >0 deducts 20 |

Example formula:

- `score = 100 - sum(weight_i * penalty_i)`.
- `status`: `green >= 90`, `yellow >= 75`, `red < 75`.

Notes:

- Scores are for visualization and routing only.
- L2/L3 can reduce latency weights and raise quality/cost weights.

## 3.2 L1/L2/L3 Runbook Template

| Tier | Trigger | Action | Rollback/Degrade | Owner |
| --- | --- | --- | --- | --- |
| L1 | e2e P99 > L1 baseline (see 6.7) | isolate resources + watermark tune | degrade to minute-only | platform/data |
| L1 | patch backlog > threshold | pause publish + backfill | rollback to prior version | data |
| L2 | delay > L2 baseline (see 6.7) | expand queue + limit concurrency | degrade to L3 baseline window (see 6.7) | platform |
| L3 | delay > L3 baseline (see 6.7) | rerun failed jobs | degrade to snapshot | data |

Notes:

- L1 response must stabilize within 5 minutes.
- L2/L3 allow manual intervention but require audit records.

## 3.3 Replay/Degrade/Rollback Drill Checklist

| Drill | Frequency | Goal | Acceptance |
| --- | --- | --- | --- |
| L1 hot path replay | monthly | stable patch mechanism | PIT gap = 0 |
| Schema rollback | quarterly | rollback is executable | recovery <= 10 min |
| Access revoke | monthly | audit and revoke | revoke <= 5 min |
| Hot/cold migration | semi-annual | cost control | no query degradation |

Notes:

- Drill outputs enter runbook records.
- Include both peak and off-peak sessions.

## 3.4 Order Book and Microstructure Strategy

Goal: preserve L2/L3 depth while stabilizing L1.

- `book_update` append-only for replay.
- `book_state` (PKEY/in-memory) for current state and risk queries.
- `book_snapshot` every N seconds or M updates for fast rebuilds.
- Use `seq`/`exchange_ts` for order and disorder checks; late data goes to patch.
- L1 publishes top-of-book or top-N; full depth reserved for research.

Example fields:

- `date`, `ts`, `sym`, `side`, `price`, `size`, `level`, `action`, `seq`, `src`.

Notes:

- Isolate resources for high-frequency books.
- Normalize `action` to `add/update/delete` for replay consistency.

## 3.5 Multi-Source Market Data Fusion

Goal: improve availability and traceability while avoiding single-source bias.

- Preserve `src`, `ingest_time`, `latency_ms`, `quality_rank` per record.
- Define primary/secondary strategy by trading hours.
- Build `best_quote`/`best_trade` as the gold source.
- Divergence above threshold triggers `quality.pass=false` and anomaly reports.

Key metrics:

- coverage, divergence, latency_delta.

## 3.6 Trading Calendar and Timezone Alignment

Suggested tables:

- `calendar`(trade_date, exch, tz, session_start, session_end, is_trading_day)
- `session`(trade_date, session_id, open_ts, close_ts, half_day_flag)

Principles:

- Persist `event_time` and `ingest_time` at write.
- Derive `trade_date` from `calendar`, not `date(event_time)`.
- DST and half-day sessions must be in `calendar`.

Corporate actions:

- Manage adjustment factors separately with `adj_factor` views.
- Distinguish adjusted vs raw outputs explicitly.

## 3.7 Real-Time Risk and Limit Monitoring

Goal: use streaming engines for risk alerts.

- `positions` stored in PKEY/state tables.
- Join market streams with `positions` via `aj`/stream joins.
- Emit metrics to `risk_rt` and alerts to `risk_alert`.

Minimum metrics:

- `exposure_abs`, `exposure_net`, `var_1d`, `limit_breach_flag`.

## 3.8 Feature Service and Online/Offline Consistency

Goal: use the same feature logic for research and online inference.

Suggested structures:

- `feature_registry`(feature_id, expr, window, version, owner, ttl)
- `feature_offline` (batch results, PIT replay)
- `feature_online` (streaming results, low latency)

Consistency principles:

- Reuse the same UDF/script logic.
- Use `as_of_time` + `valid_from/valid_to` to align history and real time.
- Bind `feature_version` to `schema.version` for reproducible backtests.
