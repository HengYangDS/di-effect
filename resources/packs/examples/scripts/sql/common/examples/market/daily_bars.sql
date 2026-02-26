-- Daily bars extract (example)
SELECT
  bar_id,
  symbol,
  trade_date,
  open,
  close,
  volume,
  updated_at,
  source,
  vendor
FROM daily_bars
ORDER BY trade_date, symbol;
