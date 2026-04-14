---
Status: stable
Date: 2026-04-14
---

# Core Templates: Source Onboarding

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-07.07 Source Onboarding Mapping (Current Environment)

| Upstream source | Recommended ingest           | DolphinDB capability         | Notes                                       |
| --------------- | ---------------------------- | ---------------------------- | ------------------------------------------- |
| MySQL sync      | CDC + batch ingest           | MySQL plugin / ETL           | validate CDC latency and idempotency        |
| FTP files       | batch ingest                 | `loadTextEx`                 | partition files to avoid large single files |
| Object storage  | batch ingest                 | S3/OSS plugin + `loadTextEx` | good for cold replays                       |
| API fetch       | external collector to ingest | Python/Java API              | normalize event_time/ingest_time            |
| MDL intraday    | streaming ingest             | stream table + engines       | focus on P99 latency/backpressure           |
| Colo backhaul   | streaming ingest             | stream table + subscription  | requires stable backhaul                    |
| Local files     | batch ingest                 | `loadText`/`ploadText`       | fast PoC validation                         |