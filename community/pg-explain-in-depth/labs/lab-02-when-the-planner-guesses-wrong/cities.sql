-- cities.sql: gives every customer a city in their own country (3 cities per country, 8,333 or 8,334 customers each).
-- ./lab setup p2 runs it (with psql's -f); from psql it would be:  \i /sql/cities.sql
-- The city follows from the customer's id, like the country does, so everyone gets the same cities.

\timing on
ALTER TABLE customers ADD COLUMN IF NOT EXISTS city text;

UPDATE customers
SET city = (ARRAY['Berlin', 'Hamburg', 'Munich',  'Paris', 'Lyon', 'Marseille',  'Mumbai', 'Delhi', 'Bengaluru',
                  'New York', 'Chicago', 'Austin',  'London', 'Leeds', 'Glasgow',  'Sao Paulo', 'Rio', 'Recife',
                  'Tokyo', 'Osaka', 'Kyoto',  'Amsterdam', 'Utrecht', 'Rotterdam'])[1 + (id % 8) * 3 + ((id / 8) % 3)];

-- Fresh statistics for customers, city included.
VACUUM ANALYZE customers;
