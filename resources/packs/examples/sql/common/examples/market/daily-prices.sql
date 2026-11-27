-- Daily prices extract (example)
SELECT
  trade_date,
  symbol,
  open,
  close
FROM daily_prices
ORDER BY trade_date, symbol;
