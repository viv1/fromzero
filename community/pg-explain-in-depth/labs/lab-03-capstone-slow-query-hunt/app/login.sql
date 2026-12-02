-- login.sql: the sign-in form finds the customer by email, whatever the case the customer typed it in.
\set cid random(1, 200000)
SELECT id, country FROM customers WHERE lower(email) = lower('User' || :cid || '@Example.com');
