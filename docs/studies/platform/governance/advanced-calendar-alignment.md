---
Status: stable
Date: 2026-04-14
---

# Metadata and Runbooks: Calendar Alignment

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-03.06 Trading Calendar and Timezone Alignment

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