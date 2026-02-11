# 07 Core Templates: POC Execution

## 7.7 Source Onboarding Mapping (Current Environment)

| Upstream source | Recommended ingest | DolphinDB capability | Notes |
| --- | --- | --- | --- |
| MySQL sync | CDC + batch ingest | MySQL plugin / ETL | validate CDC latency and idempotency |
| FTP files | batch ingest | `loadTextEx` | partition files to avoid large single files |
| Object storage | batch ingest | S3/OSS plugin + `loadTextEx` | good for cold replays |
| API fetch | external collector -> ingest | Python/Java API | normalize event_time/ingest_time |
| MDL intraday | streaming ingest | stream table + engines | focus on P99 latency/backpressure |
| Colo backhaul | streaming ingest | stream table + subscription | requires stable backhaul |
| Local files | batch ingest | `loadText`/`ploadText` | fast PoC validation |

## 7.8 POC Execution Cadence

### 2-4 week cadence

- Week 1: cluster deployment, baseline schemas, sample ingest.
- Week 2: L1 hot path PoC (tick -> minute_base -> patch -> publish).
- Week 3: L2/L3 enrich + PIT reconciliation with replay.
- Week 4: mixed workload tests + HA drills + final report.

### Exit criteria

- Meet 7.5 thresholds, including L1 latency, patch backlog, and PIT diff.
- Isolation and recovery meet targets.
