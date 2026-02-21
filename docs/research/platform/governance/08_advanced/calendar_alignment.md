# 03 Metadata and Runbooks: Calendar Alignment

- **Last Updated**: 2026-02-20

______________________________________________________________________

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
