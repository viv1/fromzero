-- shop.sql: the shop this course works on. 200,000 customers, 2,000,000 orders.
-- Run it once:  docker exec explain-db psql -U postgres -d shop -f /sql/shop.sql
-- The data is generated from a fixed seed, so everyone gets the same rows.
-- Running it again drops and recreates both tables.

\timing on
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    id         bigint PRIMARY KEY,
    email      text NOT NULL,
    country    text NOT NULL,
    created_at timestamptz NOT NULL
);

CREATE TABLE orders (
    id          bigint PRIMARY KEY,
    customer_id bigint NOT NULL REFERENCES customers (id),
    status      text NOT NULL,          -- delivered / shipped / pending / cancelled
    total_cents integer NOT NULL,
    created_at  timestamptz NOT NULL    -- grows with id: newer orders have bigger ids
);

SELECT setseed(0.42);

INSERT INTO customers
SELECT i,
       'user' || i || '@example.com',
       (ARRAY['DE','FR','IN','US','GB','BR','JP','NL'])[1 + (i % 8)],
       timestamptz '2023-01-01' + (i * interval '7 minutes')
FROM generate_series(1, 200000) AS i;

INSERT INTO orders
SELECT i,
       1 + floor(random() * 200000)::bigint,
       CASE WHEN r < 0.90 THEN 'delivered'
            WHEN r < 0.96 THEN 'shipped'
            WHEN r < 0.99 THEN 'pending'
            ELSE 'cancelled' END,
       500 + floor(random() * 20000)::int,
       timestamptz '2024-01-01' + (i * interval '47 seconds')
FROM (SELECT i, random() AS r FROM generate_series(1, 2000000) AS i) AS g;

-- Collect the statistics the planner uses (lesson 4 is about them).
VACUUM ANALYZE customers;
VACUUM ANALYZE orders;
