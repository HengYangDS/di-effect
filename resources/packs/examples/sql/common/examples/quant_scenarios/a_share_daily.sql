-- A-share daily snapshot query (example).
-- Params:
--   :ds - trade date (YYYY-MM-DD)

SELECT
  trade_date,
  symbol,
  open,
  high,
  low,
  close,
  volume,
  vwap
FROM a_share_daily
WHERE trade_date = :ds
ORDER BY symbol;
