# Plan: Postgres: Reading EXPLAIN in Depth
shape: deep dive
starting point: new to it
goal: take a slow query from my app's logs, run EXPLAIN ANALYZE on it, and say why it's slow and what would fix it
## Lessons
1. Why a query is slow
2. Reading a plan
3. How rows are found
4. Estimates and joins
5. In production
## Practicals
0. Your Postgres
1. Where the time goes
2. When the planner guesses wrong
3. Capstone: slow-query hunt
- Own practical: lesson 1 (P0), because this course was written before "one practical per two lessons", when P0 was a separate warm-up

## Promises

What one page says another covers; each must stay true when either page changes.

- P0 task 2, formerly task 3 ("You may also see a `written=` count ... lesson 2 explains it") → lesson 2 explains `written=` (and `dirtied=`) in its Buffers section: kept (batch 2).
- Lesson 1 ("Lesson 3 explains why this is a two-step Bitmap scan") → lesson 3, "Four ways to find rows": kept.
- Lesson 1 Go deeper ("Lesson 2 reads `loops` in joins") → lesson 2, "loops: when a node runs many times": kept.
- Lesson 1 Check yourself 3 ("lesson 3 measures" the index against Seq Scan choice) → lesson 3, "How much of the table you need decides": kept.
- Lesson 1 Check yourself 2 ("lesson 5 comes back to" warm and cold cache) → lesson 5, "Measure like with like: the cache": kept (batch 4).
- Lesson 2 ("Lesson 4 is about when [estimate and real] are far apart") → lesson 4, "The problem" and "Where estimates come from": kept (batch 3).
- Lesson 2 Check yourself 1 (fewer lookups, "another join method ... lesson 4 covers") → lesson 4, "Three ways to join": kept (batch 3).
- P1 task 4 (the `lower()` row estimate is a guess, "Lesson 4 is about guesses like this one") → lesson 4, "When there is nothing to look up" (the 0.5% guess, 4167 = 10,000 / 2.4): kept (batch 3).
- shop.sql comment (statistics, "lesson 4 is about them") → lesson 4, "Where estimates come from": kept (batch 3).
- Lesson 4 ("Practical 2 measures it": correlated columns) → P2 task 2: kept (batch 3).
- Lesson 4 ("Practical 2 has you find one": a wrong estimate picking the wrong join) → P2 task 1: kept (batch 3).
- Lesson 4 ("Practical 2 has one": a plan chosen to avoid a hash that won't fit) → P2 task 3: kept (batch 3).
- P2 task 3 ("lesson 4's 19,200 MB") → lesson 4, Common misunderstandings: kept (batch 3).
- Lesson 5 (pg_stat_statements: "Practical 3 sets it up") → P3 task 1: kept (batch 4).
- Lesson 5 checklist (lessons 2, 3, 4 for where / why) → lesson 2 "Finding the slow node", lesson 3 "When the index can't be used at all", lesson 4 "The problem": kept.

## Details

- Title and slug: Postgres: Reading EXPLAIN in Depth, `pg-explain-in-depth`
- For: someone new to Postgres who has a slow query and wants to know why
- Lesson 1: the problem (the same query at 2 ms one day and 4 s the next), the idea (Postgres picks a plan; EXPLAIN shows it), and only what that rests on: tables stored as pages, what an index is, the planner estimating before it runs anything.
- Lesson 2: the node tree, reading it inside out, cost vs actual time, rows and loops, BUFFERS, finding the node where the time goes.
- Lesson 3: Seq, Index, Index Only and Bitmap scans; when an index isn't used (a function on the column, type mismatch, low selectivity); the planner's cost settings.
- Lesson 4: where row estimates come from (statistics, ANALYZE); nested loop, hash and merge joins; one wrong estimate choosing the wrong join; sorts and hashes spilling to disk (work_mem).
- Lesson 5: finding slow queries (pg_stat_statements, log_min_duration_statement, auto_explain); a checklist; gotchas: warm vs cold cache, generic plans for prepared statements, EXPLAIN ANALYZE runs writes.
- P0: run postgres:19 in Docker, load a shop dataset from a setup script you're given, connect with psql, first EXPLAIN. At most 4 tasks, about 20 minutes.
- P1: EXPLAIN (ANALYZE, BUFFERS) to find the slowest node, add the right index, measure before and after. Break it: a function on the column stops the index being used.
- P2: stale statistics and correlated columns make a bad estimate pick a bad join; fix with ANALYZE and CREATE STATISTICS; a sort spilling to disk, fixed with work_mem.
- Batch 3 change, from measurements: in P2 the stale-statistics backlog is the bad join (Hash Join 603 ms → Nested Loop 2.3 ms); fixing the correlated-column estimate (Berlin) gave a plan no faster, and P2 says so; the work_mem task is a plan change (GroupAggregate over the index, 7.2 s → HashAggregate 2.3 s), with the plain sort spill shown in lesson 4.
- Lab script retrofit (2026-11-25): `tools/lab` replaces the checker; a copy that doesn't know a practical says `./lab update`.
- Batch 4, from measurements: lesson 5 measures pg_stat_statements on a workload of earlier pages' queries (its My orders query is also the capstone's fast my-orders.sql; the capstone's two slow queries stay unseen); the capstone's app is three pgbench files (login by lower(email), My orders, a daily report on created_at::date); its Break it is the IMMUTABLE error for an index on created_at::date.
- P3 capstone: turn on pg_stat_statements, run a given workload that stands in for "the app", find its slowest queries, diagnose each from its plan, fix it, write the before/after numbers in a report; the checker re-runs them.
- Lab setup: D (Docker app containers), official postgres:19 image. Plumbing (`./lab setup`): the container `explain-db`, the volume `explain-data`, the `sql/` mount, loading shop.sql (p0) and cities.sql with its VACUUM ANALYZE customers (p2, at the start of its task 2, so task 1 runs on the customers table as it was measured; reset replays it in that place), the files a practical hands out (p3's app). The lesson (typed by the learner): every EXPLAIN, CREATE INDEX / DROP INDEX, ANALYZE / VACUUM, CREATE STATISTICS, P2's UPDATE, SET and ALTER SYSTEM, docker restart, pgbench. P0 explains `docker exec -it explain-db psql` and shows the docker run in a Go deeper.
- Language: SQL and shell; lab script `./lab setup|check|reset pN`, `./lab update` (python3 stdlib, runs psql in the learner's container; EXPLAIN_DB names another container). Reset replays P0–P2's solutions from the pages; every practical is resettable.
- Verification: every command run on this machine (Raspberry Pi 4) in a scratch container `fzv-pg-explain-in-depth-db` on a free port.
- Second reader: on (course-reviewer after each batch).
- Note from batch 1 review: P0 already indexes customer_id for the lesson 1 query; P1 uses a different slow query.
