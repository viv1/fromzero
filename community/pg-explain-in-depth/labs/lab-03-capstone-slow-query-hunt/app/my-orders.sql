-- my-orders.sql: the "My orders" page shows a customer's 10 newest orders.
\set cid random(1, 200000)
SELECT id, status, total_cents, created_at FROM orders WHERE customer_id = :cid ORDER BY created_at DESC LIMIT 10;
