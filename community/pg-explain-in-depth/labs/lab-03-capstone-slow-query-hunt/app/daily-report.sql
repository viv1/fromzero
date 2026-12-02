-- daily-report.sql: the back office shows one day's orders by status, for a day in November 2026.
\set d random(0, 29)
SELECT status, count(*), sum(total_cents) FROM orders WHERE created_at::date = date '2026-11-30' - :d GROUP BY status;
