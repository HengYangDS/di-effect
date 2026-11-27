-- A-share daily snapshot (example): the whole snapshot table, in primary-key order.
SELECT
  trade_date,
  symbol,
  open,
  close,
  volume,
  updated_at,
  note
FROM a_share_daily
ORDER BY trade_date, symbol;
