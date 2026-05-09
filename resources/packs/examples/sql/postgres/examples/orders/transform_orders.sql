-- Transform orders into curated shape (example)
SELECT
  order_id,
  customer_id,
  amount,
  status,
  created_at,
  CAST(created_at AS DATE) AS order_date
FROM orders_raw;
