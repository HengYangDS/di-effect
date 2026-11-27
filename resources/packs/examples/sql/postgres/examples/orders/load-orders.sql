-- Load orders into curated table (example)
INSERT INTO orders_curated (
  order_id,
  customer_id,
  amount,
  status,
  created_at
)
SELECT
  order_id,
  customer_id,
  amount,
  status,
  created_at
FROM orders_staging;
