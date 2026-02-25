-- Merge two order sources (example)
SELECT * FROM orders_a
UNION ALL
SELECT * FROM orders_b;
