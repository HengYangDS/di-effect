-- Orders primary source (example)
SELECT
  order_id,
  customer_id,
  amount,
  status,
  created_at
FROM orders_primary
WHERE is_deleted = false;
