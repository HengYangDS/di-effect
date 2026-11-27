-- Orders extract (common example)
SELECT
  order_id,
  customer_id,
  amount,
  status,
  created_at
FROM orders
WHERE created_at >= :start_date
  AND created_at < :end_date;
