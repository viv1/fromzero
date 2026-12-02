# Evidence

All runs: PostgreSQL 19.0 (image postgres:19.0) in Docker 29.4.0 on a Raspberry Pi 4 Model B (4 GB), the shop
data from labs/lab-00-your-postgres/shop.sql. Quoted timings are a second or later run, never the first; where a page quotes one of several runs, it gives the range or says which.

# Front page

- 148 ms, 0.414 ms, 16,667 pages, 13 pages, 7 rows: 01-analyze-seq.txt and 01-analyze-index.txt
- 360 ≈ 148.256 / 0.414                                  times faster with the index
- 13 = 7 + 6                                             heap blocks exact=7, index buffers hit=6: 01-analyze-index.txt

# Lesson 1

- 8 = 8192 / 1024                                        kB per page: 01-block-size.txt
- 120 ≈ 2,000,000 / 16,667                               rows per page
- 1,999,993 = 2,000,000 - 7                              rows thrown away in total: the per-process figure 666664 is an average over loops=3
- 1,999,992 = 666,664 × 3                                what the per-loop average gives back (Go deeper on parallel)
- 2.33 ≈ 7 / 3                                           rows per loop, averaged
- 3 = 2 + 1                                              two launched workers plus the leader: loops=3 in 01-analyze-seq.txt
- 2.5 s to build the index: 2469.116 ms in 01-create-index.txt
- 13 = 7 + 6
- 360 ≈ 148.256 / 0.414
- 16,667 = 14,250 + 2,417                               pages the Seq Scan touched (hit + read): 01-analyze-seq.txt
- 5,439 and 15,771: page numbers of customer 4242's first and last rows (ctid): 01-ctid-4242.txt
- 70 = 20 + 50                                          rows checked in Check yourself 1 (made-up plan)
- 20: example: the made-up node in Check yourself 1
- 50: example: the made-up node in Check yourself 1
- 4: example: the made-up node in Check yourself 1
- 400 ms: example: the made-up query in Check yourself 2
- 12 ms: example: the made-up query in Check yourself 2
- 40,000: example: the made-up row count in Check yourself 3
- 1 minute: load time: 01:01.329 for the orders INSERT, real 1m5.537s: 00-load-shop.txt

Claims and causes:
- "the 7 rows sit on 7 different pages": Heap Blocks: exact=7 (01-analyze-index.txt) and seven different page
  numbers in the ctids (01-ctid-4242.txt).
- "spread out because rows are stored in insertion order": 01-ctid-4242.txt shows page numbers growing with id and
  created_at (5439 for id 652789 up to 15771 for id 1892567); shop.sql inserts orders in id order.
- "the 148 ms is spent going through every page": 01-analyze-index.txt returns the same 7 rows, 13 pages, 0.414 ms
- "the planner estimated 11 rows, 7 came back": rows=11 vs rows=7.00 in 01-analyze-seq.txt.
- "EXPLAIN ANALYZE shows Buffers without being asked": 01-analyze-seq.txt (run without BUFFERS, has Buffers lines)
- "rows and Rows Removed are per-loop averages": source: https://www.postgresql.org/docs/19/using-explain.html
  (EXPLAIN ANALYZE section, loops), and 666664 × 3 ≈ 2,000,000 - 7 above.

# Practical 0

- 2,000,000 and 200,000 rows: 00-load-shop.txt
- about a minute to load: 00-fresh-load.txt (orders INSERT 01:00.878)
- 130 MB and 15 MB: 00-dt.txt
- 11/11 checks: 00-fresh-check-p0.txt (fresh container, run as the learner would)
- 50 lines: source: wc -l shop.sql gives 47 ("under 50 lines")
- 666,664 per loop, 148 ms, loops=3: 00-fresh-session.txt (second EXPLAIN ANALYZE: 148.381 ms)
- 16,667 = 13,302 + 3,365                               hit + read, second EXPLAIN ANALYZE of the fresh run: 00-fresh-session.txt
- 13 = 10 + 3                                           hit + read after CREATE INDEX, fresh run: 00-fresh-session.txt
- 6 = 3 + 3                                             index node hit + read, fresh run: 00-fresh-session.txt
- "written= may appear": 00-fresh-session.txt (written=147 on the second run)
- "the hit/read split changes between runs, hit + read doesn't": 00-fresh-session.txt (13277+3390 and 13302+3365, both 16,667)
- "the first start creates the database, then Postgres restarts": 00-logs-start.txt (init process complete, then a new start as PID 1)
- "dirtied= counts only pages that had no unsaved changes yet; 0 is not printed": source: https://www.postgresql.org/docs/19/sql-explain.html (BUFFERS: "previously unmodified blocks that were changed by this query"; "only non-zero values are printed")
- dirtied varies: dirtied=2 in 00-explain-analyze-delete.txt (long-running container), dirtied=1 in 00-fresh-session.txt (fresh load); the user saw none on another fresh load
- 7 orders back after ROLLBACK, 0 inside the transaction, fresh run: 00-fresh-session.txt
- 20 minutes: example: the time estimate for the practical
- 8800: source: the book's port, the fromzero default in my-guides/config.toml

Claims:
- "EXPLAIN without ANALYZE does not run the statement": 00-explain-delete.txt: the plan has no actual times,
  and the count right after it is still 7.
- "Postgres 18+ images refuse a volume at /var/lib/postgresql/data": 00-old-volume-path.txt (postgres:19.0).

# Lesson 2

All on a fresh container (fzv-pg-explain-in-depth-p1) loaded with shop.sql plus the customer_id index (P0's state).
The revenue query runs with max_parallel_workers_per_gather = 0; quoted run: 02-revenue-run3.txt.

- 683 ms: Execution Time 683.404 ms: 02-revenue-run3.txt
- 472 ms: Seq Scan on orders actual time 427.528..472.121: 02-revenue-run3.txt
- 427 ms: first row out of the orders Seq Scan: 02-revenue-run3.txt
- 28.6 = 500.7 - 472.1                                   Hash own time (500.688 - 472.121)
- 38 ms: Seq Scan on customers 38.196: 02-revenue-run3.txt
- 112 ≈ 650.863 - 500.688 - 38.196                       Hash Join own time, rounded
- 112.0 = 650.9 - 500.7 - 38.2                           Hash Join own time (650.863 - 500.688 - 38.196)
- 32.0 = 682.9 - 650.9                                   HashAggregate own time (682.891 - 650.863)
- 0.1 ≈ 682.959 - 682.891                                Sort own time
- 69 ≈ 472.1 / 683.4 × 100                              per cent of the time in the orders Seq Scan
- 56,987 rows, 1,943,013 removed, estimate 58,593: 02-revenue-run3.txt
- 15,380: page of the first October 2026 order (ctid): 02-first-october.txt
- 92 ≈ 15,380 / 16,667 × 100                            per cent of the table read before the first match
- 15,402 = 1,860 + 13,542                                Hash Join hit = customers hit + Hash hit: 02-revenue-run3.txt
- 283 ms: parallel run, Execution Time 283.663: 02-revenue-parallel.txt
- 46,667 = 16,667 × 1 + 2,000,000 × 0.01 + 2,000,000 × 0.0025 × 2    Seq Scan on orders total cost: two conditions per row; settings in 02-cost-settings.txt; formula: https://www.postgresql.org/docs/19/using-explain.html
- 3,860 = 1,860 × 1 + 200,000 × 0.01                     Seq Scan on customers total cost
- 1.3 = 0.130 × 10                                      Bitmap Heap Scan total time over its 10 loops: 02-loops.txt
- 88 = 8.80 × 10                                        rows over 10 loops: 02-loops.txt
- 1.5 ms: Nested Loop total 1.499: 02-loops.txt
- written=14 after the UPDATE of a 2,000,000-row copy, none on the next scan: 02-written-2-scan.txt, 02-written-3-scan-again.txt
- written=147: 00-fresh-session.txt (second EXPLAIN ANALYZE right after loading, Practical 0)
- 128 MB: shared_buffers 16384 pages × 8 kB: 02-cost-settings.txt
- 128 = 16384 × 8 / 1024

Claims:
- "written = pages changed by earlier work that this query had to save to free room": source: https://www.postgresql.org/docs/19/sql-explain.html ("previously-dirtied blocks evicted from cache by this backend during query processing"); observed in 02-written-2-scan.txt after 02-written-1-dirty.txt
- "it's about what ran before; the next run doesn't show it": 02-written-3-scan-again.txt (no written=, before any CHECKPOINT)
- "a node's actual time includes its children": arithmetic above (Hash 500.7 ≥ its child 472.1; Hash Join 650.9 ≥ 500.7 + 38.2); docs: cost of an upper-level node includes its children, Buffers include child nodes: https://www.postgresql.org/docs/19/using-explain.html
- "loops: actual time and rows are per-execution averages": source: https://www.postgresql.org/docs/19/using-explain.html
- "the first row of the orders Seq Scan comes after 427 ms because October's rows are at the end of the table": 02-first-october.txt (first match on page 15,380); a scan reads pages in order (Seq Scan)
- "the parallel plan is a different shape": 02-revenue-parallel.txt (Gather Merge, Partial HashAggregate)

- 1,250 = 0.025 × 50,000                                Check yourself 1 (made-up plan)
- 0.025: example: the made-up plan in Check yourself 1
- 0.020: example: the made-up plan in Check yourself 1
- 50,000: example: loops in the made-up plan in Check yourself 1
- 1.4 s: example: the made-up query time in Check yourself 1
- 20.1 = 900.1 - 880.0                                  Check yourself 2 (made-up plan)
- 900.1: example: the made-up plan in Check yourself 2
- 880: example: the made-up plan in Check yourself 2
- 0.1: example: the made-up plan in Check yourself 2
- 300: example: written=300 in Check yourself 3

- 584 to 683 ms: five no-parallel runs: 02-revenue-run2.txt (584.359) to 02-revenue-run3.txt (683.404); also run1 595.561, after-checkpoint 593.952, after-checkpoint2 632.611
- 510 = 170 × 3                                        why parallel loop times are not multiplied: 10-session.txt
- 170 ms × 3 and 204 ms: 10-session.txt (Parallel Seq Scan ..170.149 loops=3; Execution Time 204.239)

# Practical 1

Fresh container, P0 done as written, then one psql session as the learner types it: 10-session.txt.

- 204 ms: second run with no index, Execution Time 204.239: 10-session.txt
- 170 ms: Parallel Seq Scan actual time ..170.149 (per loop): 10-session.txt
- 646,798 rows removed per loop, loops=3: 10-session.txt
- 59,606 pending orders: Bitmap Index Scan rows=59606.00: 10-session.txt; 03-status-counts.txt
- 274 ms: first run after CREATE INDEX on status (read=13103): 10-session.txt
- 113.8 ms: second run with the status index: 10-session.txt
- 3.6 s: CREATE INDEX on status, 3559.468 ms: 10-session.txt
- 5.7 s: CREATE INDEX on (status, created_at), 5718.377 ms: 10-session.txt
- 0.133 ms, 10 pages (hit=10), rows=20: second run with (status, created_at): 10-session.txt
- 815 ms: second lower(status) run, Execution Time 815.506: 10-session.txt
- 10000 estimate for lower(status) vs 62,000 for status: rows=10000 / rows=62000: 10-session.txt
- 9/9 checks: 10-check-p1.txt
- 0.203 ms with the expression index: 10-expression-index.txt
- 1,500: source: 204.239 / 0.133 = 1,535.6, "over 1,500 times": 10-session.txt
- 1,000: source: "over a thousand times faster" in the goal, 204.239 / 0.133 = 1,535.6: 10-session.txt
- 12 ≈ 182.499 - 170.149                                Sort own time, per process: 10-session.txt
- 22 ≈ 204.149 - 182.499                                Gather Merge own time: 10-session.txt
- 2,219: second run's read with the status index: 10-session.txt
- 13,103: first run's read with the status index: 10-session.txt
- 16,667 = 10,873 + 5,794                              scan's own pages, Task 1 second run: 10-session.txt
- 16,667 = 15,979 + 688                                 scan's own pages, lower() second run: 10-session.txt
- 646,798 per process, both runs: 10-session.txt
- 9/9 with the (status, created_at DESC) index too: 10-check-p1-desc.txt
- 4167 vs 25833: per-process row estimates, lower(status) vs status: 10-session.txt
- 30 minutes: example: the time estimate for the practical

Claims:
- "the status index still fetches every pending order and sorts them to keep 20": 10-session.txt (Bitmap Index Scan rows=59606, Sort top-N heapsort, Limit rows=20)
- "the (status, created_at) index hands rows over newest first, so Limit stops after 20, no Sort": 10-session.txt (Index Scan Backward rows=20.00, no Sort node)
- "lower() makes the planner skip the index: it indexes status, not lower(status)": 10-session.txt (Filter: (lower(status) = 'pending'::text) on a Seq Scan) and 10-expression-index.txt (an index on lower(status) is used)
- "the lower() run is slower than no index at all": 815.506 vs 204.239: 10-session.txt (observed, not explained)

# Lesson 3

Same container after Practical 1 (indexes: 03-indexes.txt). Each quoted run is the second of two.

- 19,915 / 120,127 / 1,800,352 / 59,606 rows per status: 03-status-counts.txt
- 1.0 ≈ 19,915 / 2,000,000 × 100                        per cent cancelled
- 6.0 ≈ 120,127 / 2,000,000 × 100                       per cent shipped
- 90.0 ≈ 1,800,352 / 2,000,000 × 100                    per cent delivered
- 3.0 ≈ 59,606 / 2,000,000 × 100                        per cent pending
- 57 ms Bitmap vs 218 ms Parallel Seq Scan (cancelled): 03-status-cancelled.txt (56.705), 03-status-cancelled-noindex.txt (217.656)
- 11,673 heap blocks for cancelled: 03-status-cancelled.txt
- 70 ≈ 11,673 / 16,667 × 100                           per cent of pages for 1 per cent of rows
- 214 ms Bitmap vs 214 ms Parallel Seq Scan (shipped): 03-status-shipped.txt (214.315), 03-status-shipped-noindex.txt (213.663)
- 16,657 heap blocks for shipped: 03-status-shipped.txt
- 784 ms Seq Scan vs 1,099 ms Bitmap (delivered): 03-status-delivered.txt (784.485), 03-status-delivered-noseq.txt (1099.118)
- 3.5 ms, Heap Fetches: 0, 37 pages: index-only run, 3.476 ms: 03-index-only.txt
- 259 ms numeric comparison, Filter ((customer_id)::numeric = 4242.0): 03-numeric.txt
- 433 to 448 ms Index Scan with random_page_cost = 1.1; 245 to 283 ms Bitmap with the default: 03-rpc-vs-default-5x.txt
- random_page_cost 4, seq_page_cost 1: 02-cost-settings.txt
- Index Searches: 9 and 250 ms for the revenue query with (status, created_at): 03-revenue-skip-scan.txt (249.873)
- 476 heap blocks: 03-revenue-skip-scan.txt

- 25,538 = 16,667 + 8,871                              forced Bitmap for delivered: table + index pages: 03-status-delivered-noseq.txt
- 9 searches, 4 status values: 03-revenue-skip-scan.txt, 03-status-counts.txt
- 584–683 ms to 250 ms: 02-revenue-run2.txt, 02-revenue-run3.txt, 03-revenue-skip-scan.txt
- 37 pages: Buffers shared hit=37: 03-index-only.txt
- 48,000: example: Heap Fetches in Check yourself 3
- 16,657 of 16,667 pages for shipped: 03-status-shipped.txt, 01-table-sizes.txt
- 815 ms: 10-session.txt
- 10 pages: hit=10: 10-session.txt

Claims:
- "the planner chose the faster plan for 1% and 90%, and a plan as fast as the alternative for 6%": 03-status-cancelled.txt, 03-status-shipped.txt, 03-status-delivered.txt and their -noindex / -noseq runs
- "a few per cent of rows can be spread over most of the pages": 03-status-cancelled.txt (Heap Blocks exact=11673 for 19,915 rows)
- "Index Scan with random_page_cost 1.1 was slower here": 03-rpc-vs-default-5x.txt, 5 alternating runs each. One earlier run in the batch 2 walk showed 204 ms for the Index Scan (capture overwritten when fixing a naming bug); the 5 alternating runs are what the page quotes.
- "an index-only scan answers from the index alone when the visibility map says the page is all-visible": source: https://www.postgresql.org/docs/19/indexes-index-only-scans.html; Heap Fetches: 0 in 03-index-only.txt
- "skip scan: 9 index searches for 4 status values": source: https://www.postgresql.org/docs/19/indexes-multicolumn.html; Index Searches: 9 in 03-revenue-skip-scan.txt
- "casting the column defeats the index": 03-numeric.txt (Filter on (customer_id)::numeric, Seq Scan, while customer_id = 4242 uses the index in 01-analyze-index.txt)

# Lesson 4

Measured on fzv-pg-explain-in-depth-l4b: a new container with P0 and P1 replayed as written (/tmp/fzv-pg-explain-in-depth/replay.sh), the learner's state before lesson 4. Forced-join and sort timings: 3 runs each (04-join10-*-1..3, 04-joinoct-*-1..3, 04-sort-*-1..3); the page gives the range.

- 30,000 = 300 × 100   300 × default_statistics_target: source: analyze.c, stats->minrows = 300 * stats->attstattarget, https://github.com/postgres/postgres/blob/master/src/backend/commands/analyze.c; 100 in 04-stats-target.txt
- 0.029833334: 04-stats-status.txt
- 90.1% (delivered's share, 0.9009333 as a percentage): 04-stats-status.txt
- 59,667 ≈ 0.029833334 × 2,000,000   rows=59667 in 04-est-pending.txt
- 56,933: 04-est-pending-after-analyze.txt (the next ANALYZE, from 04-lower-stats.txt)
- 10,000 = 2,000,000 × 0.005   0.005 = 1/200: var_eq_const uses 1.0 / get_variable_numdistinct(), which returns DEFAULT_NUM_DISTINCT (200) without statistics: source: https://github.com/postgres/postgres/blob/master/src/backend/utils/adt/selfuncs.c and https://github.com/postgres/postgres/blob/master/src/include/utils/selfuncs.h ; rows=10000 in 04-lower-before.txt
- 200: source: DEFAULT_NUM_DISTINCT, selfuncs.h (link above)
- 4167 ≈ 10,000 / 2.4   2.4 = 2 workers + leader 1 − 0.3 × 2: source: get_parallel_divisor, https://github.com/postgres/postgres/blob/master/src/backend/optimizer/path/costsize.c ; rows=4167 in 10-session.txt
- 0.4 = 1 − 0.3 × 2
- 1.6–1.7 ms: 04-join10-nl-2.txt, 04-join10-nl-3.txt (1.743, 1.573; run 1, 2.823, left out)
- 750–773 ms: 04-join10-hash-2.txt, 04-join10-hash-3.txt
- 107–108 ms: 04-join10-merge-2.txt, 04-join10-merge-3.txt (108.052, 106.574)
- 690–704 ms: 04-joinoct-nl-2.txt, 04-joinoct-nl-3.txt
- 252–263 ms: 04-joinoct-hash-2.txt, 04-joinoct-hash-3.txt
- 327–338 ms: 04-joinoct-merge-2.txt, 04-joinoct-merge-3.txt (337.699, 326.818)
- 49,564 lookups, Memoize hits 7,423: 04-joinoct-nl-2.txt
- 7,423 = 56,987 − 49,564
- 13.0 ≈ 7,423 / 56,987 × 100
- 921–929 ms: 04-sort-64MB-2.txt, 04-sort-64MB-3.txt
- 1,031–1,047 ms: 04-sort-4MB-2.txt, 04-sort-4MB-3.txt
- 4 MB, hash_mem_multiplier 2: 04-hash-mem.txt; source: https://www.postgresql.org/docs/19/runtime-config-resource.html
- 19,200 = 100 × 3 × 64   example: connections × nodes × MB in Common misunderstandings
- 40000.00: example: Check yourself 1
- 120000: example: Check yourself 3
- 256: example: Check yourself 3

Claims:
- Check yourself 2, CREATE STATISTICS on (date_trunc('day', created_at)) works on PG 19: 04-date-trunc-stats.txt (dropped afterwards)
- "the planner multiplies the shares of two conditions joined by AND": source: https://www.postgresql.org/docs/19/planner-stats.html (extended statistics section); measured in P2 task 2 (rows=440 per process, 20-session.txt)
- "CREATE STATISTICS only declares; ANALYZE collects": 04-lower-stats.txt (rows=10000 right after CREATE STATISTICS, 56933 after ANALYZE); again in 20-session.txt (rows=440 before ANALYZE customers)
- "Hash Join reads all 2,000,000 orders for 10 customers": Seq Scan on orders rows=2000000 in 04-join10-hash-2.txt
- "planner's choice in bold": 04-join10-nl-2.txt and 04-joinoct-hash-2.txt ran with no enable_* switch
- "Memoize keeps each lookup by customer_id": Cache Key: o.customer_id, Hits/Misses in 04-joinoct-nl-2.txt

# Practical 2

Walked on a new container, fzv-pg-explain-in-depth-p2: P0 and P1 replayed exactly as written (replay.sh: checker 11/11 and 9/9), then P2 as one psql session (20-session.txt), a new session for the Break it (20-new-session.txt), the checker before (20-check-p2-before.txt, 6/12) and after (20-check-p2.txt, 12/12). Quoted plans are the second run of each.

- 59395: 20-session.txt (UPDATE 59395, n_mod_since_analyze 59395)
- 211: 20-session.txt rows=211.00; 20-check-p2.txt
- 3 ≈ 60,134 / 2,000,000 × 100
- 200,050 = 50 + 0.1 × 2,000,000   source: autovacuum_analyze_threshold 50, autovacuum_analyze_scale_factor 0.1, https://www.postgresql.org/docs/19/runtime-config-vacuum.html
- 20%: source: autovacuum_vacuum_scale_factor 0.2, same page
- 603 ms: Execution Time 602.690 in 20-session.txt; 2.3 ms: 2.272
- 30,000 = 300 × 100   as in lesson 4
- 8 of 30,000: most_common_freqs 0.00026666667 for pending in 20-stats-after.txt; 0.00026666667 × 30,000 = 8
- 533 ≈ 8 / 30,000 × 2,000,000
- 1,056 ≈ 440 × 2.4
- 8,333 = 2,777.67 × 3 (rows=2777.67 loops=3, 20-session.txt; 8333 in 20-check-p2.txt)
- 1,042 ≈ 200,000 / 8 / 24
- 402 ms: 20-session.txt, 401.833, second run before the statistics
- 392–402 ms: 20-session.txt, 401.833 and 391.879 (the run after CREATE STATISTICS, same plan); the first run, 603.785, is left out as a first run
- 8,133 ≈ 3,389 × 2.4; rows=8133 in 20-berlin-costs.txt
- 41,254 and 34,119: 20-berlin-costs.txt (Nested Loop forced: cost 41254.12), 20-session.txt (Hash Join plan: cost 34118.91)
- 477–518 ms: 517.844 and 477.105 in 20-session.txt
- 7.2 s: 7208.069 ms in 20-session.txt; 6.2 s: Index Scan actual 6201.012
- 2,001,707 = 1,899,819 + 101,888
- 17,162 = 16,273 + 889   the Seq Scan of orders at 64 MB reads the whole table after task 1's UPDATE (20-session.txt)
- 3.3 s: 20-spend-hash-4mb-serial.txt (3321.699 ms, the second of two runs in one session; first 3505.827), at 4 MB with enable_indexscan and parallel workers off, on the walk container after the walk. (20-spend-hash-4mb.txt, 2,180 ms, was the same test with two workers; replaced after the recheck, as it was not like for like.)
- 190,471: 20-spend-hash-4mb-serial.txt (Limit cost 190470.65); 123,370: 20-new-session.txt (Limit cost 123370.20); 52,814: 20-session.txt (Limit cost 52814.40 at 64 MB)
- 1 ≈ 3.3 − 2.3
- 4 ≈ 7.2 − 3.3
- 2.3 s: 20-session.txt, 2264.167 and 2359.256 ms
- 12,313 kB: Memory Usage in 20-session.txt; 8 MB = 4 MB × 2 (04-hash-mem.txt)
- 178,819: rows= estimate in 20-session.txt
- 19,200 = 100 × 3 × 64   lesson 4's example
- 13 checks: 20-check-p2.txt (re-run after the reviewer's fix added the dead-row check); the dead-row check failing: 20-check-p2-dead.txt (20,000 dead rows made on l4b)

Claims:
- "the index still lists the old versions; VACUUM removes them": Bitmap Index Scan rows=59606 against 211 live rows (20-session.txt). Proof run on l4b with the 2026-12-01 cutoff (1,200 left): VACUUM alone, statistics unchanged, cut Heap Blocks from 16,187 to 336 and Bitmap Index Scan rows from 59,606 to 1,200, Hash Join kept (04p-backlog-run2.txt, 04p-vacuum-only-2.txt)
- "autovacuum hasn't analyzed": last_autoanalyze empty, n_mod_since_analyze 59395 in 20-session.txt
- (superseded by the line above; kept for history) "the planner chose GroupAggregate over the index because a hash would not fit": the plan changes with work_mem alone (20-session.txt); the hash used 12,313 kB, more than 4 MB × 2. Forced hash at 4 MB on l4: Planned Partitions 4, Disk Usage (04-spend-4mb-hash.txt). The page states the memory sizes and the plan change, not the planner's internal reasoning.
- "SET lasts for one session": 20-new-session.txt (4MB, GroupAggregate)
- "the spill cost about 1 second; the planner's choice about 4 more": the forced serial hash at 4 MB spilled (Planned Partitions 4, Disk Usage 31744kB) and took 3,322 ms (20-spend-hash-4mb-serial.txt), against 7,208 ms for the planner's serial GroupAggregate and 2,264–2,359 ms for the serial hash at 64 MB (20-session.txt)
- "8,333 per city" and the cities: cities.sql; DE rows in the l4 run (03-style GROUP BY not saved); 8333 in 20-check-p2.txt
- Cutoff 2026-12-20 chosen over 2026-12-01: with 1,200 left the post-ANALYZE estimate fell on both sides of the Nested Loop / Hash Join line (1,000 → Nested Loop on l4; 1,400 → Hash Join, 04p-then-analyze.txt); with 211 left, six ANALYZEs gave 67–400 and a Nested Loop each time.

# Practical 1 (batch 3 change)

- "this checker doesn't know p1 yet": 10-check-unknown.txt (a copy of the checker without p1, standing in for an older download)

# Lesson 5

Measured on fzv-pg-explain-in-depth-p2, the walk container of Practical 2 (a learner's state after P2), with pg_stat_statements loaded (05-alter-system.txt, 05-restart.txt, 05-create-ext.txt). Lesson workload: /tmp/fzv-pg-explain-in-depth/l5w/ (my-orders.sql, packing.sql, revenue.sql), 05-workload.txt.

- 30 seconds, 4 connections: -T 30 -c 4 in 05-workload.txt
- 249, 73801, 296.4, 12457, 21848, 1.8, 1086, 5377: 05-top.txt
- 250ms: 05-log-set.txt
- 314.983 ms: 05-log-lines-full.txt
- 257.056 ms, 247.870..257.024: 05-auto-explain-log.txt
- 17,162 = 7 + 17,155   hit=7 read=17155 in 05-cache-drop-1.txt (the table after P2's UPDATE and VACUUM)
- 13 (animation, not in the lesson text): hit=3 read=10 in 05-cache-drop-1.txt, first run
- 3,040 = 3.040 × 1,000   animation, µs: 05-cache-drop-1.txt first 4242 run
- 820 = 0.820 × 1,000   animation, µs: 05-cache-restart-1.txt first 4242 run
- 135 = 0.135 × 1,000   animation, µs: 05-cache-drop-1.txt second 4242 run
- 3.0–3.3 ms: 05-cache-drop-1.txt, 05-cache-drop-2.txt, 05-cache-drop-3.txt, first 4242 run (3.040, 3.179, 3.263)
- 568–586 ms: 05-cache-drop-1.txt, 05-cache-drop-2.txt, 05-cache-drop-3.txt, first sum run (576.719, 585.513, 568.356)
- 0.82–0.85 ms: 05-cache-restart-1.txt, 05-cache-restart-2.txt, 05-cache-restart-3.txt, first 4242 run (0.820, 0.853, 0.846)
- 307–345 ms: 05-cache-restart-1.txt, 05-cache-restart-2.txt, 05-cache-restart-3.txt, first sum run (326.910, 344.896, 307.129)
- 0.13–0.15 ms: 05-cache-drop-1.txt, 05-cache-drop-2.txt, 05-cache-drop-3.txt, 05-cache-restart-1.txt, 05-cache-restart-2.txt, 05-cache-restart-3.txt: second 4242 run in all six (0.135, 0.129, 0.146, 0.142, 0.132, 0.144)
- 310–353 ms: 05-cache-drop-1.txt, 05-cache-drop-2.txt, 05-cache-drop-3.txt, 05-cache-restart-1.txt, 05-cache-restart-2.txt, 05-cache-restart-3.txt: second sum run in all six (326.926, 352.888, 342.920, 329.992, 349.981, 310.085)
- 540 ≈ 539.696: 05-cache-drop-1.txt
- 14–24 ms: I/O Timings shared read on the first sum run in 05-cache-restart-1.txt, 05-cache-restart-2.txt, 05-cache-restart-3.txt (24.331, 13.850, 19.975)
- 128 MB: shared_buffers 16384 pages × 8 kB: 02-cost-settings.txt (same image and settings)
- 211: 05-generic.txt / P2 (20-check-p2.txt)
- 213–220 ms: 05-generic.txt (220.442, 213.498)
- 0.38–0.41 ms: 05-generic.txt after force_custom_plan (0.410, 0.379)
- 4 values: n_distinct 4, 04-stats-status.txt
- 500,000 ≈ 208,333 × 2.4   rows=208333 per process in 05-generic.txt; 2,000,000 / 4 = 500,000
- 32,327, 1,217: 05-generic-costs.txt (custom plans for 'delivered' and 'pending'); 29,621: 05-generic.txt (generic plan)
- 26,105 ≈ (1,217 + 4 × 32,327) / 5
- generic_plans 0, custom_plans 8: 05-generic-pending-first.txt
- five runs before a generic plan: source: https://www.postgresql.org/docs/19/sql-prepare.html (Notes); 05-generic.txt shows generic_plans 2, custom_plans 5
- 360,000 = 900,000 × 0.4   example: Check yourself 1
- 36,000 = 12 × 3,000   example: Check yourself 1
- 900000, 0.4, 12, 3000: example: Check yourself 1
- 2.1 s, 90 ms: example: Check yourself 3

Claims:
- "read= means not in Postgres's cache, not from disk; I/O Timings tells which": the test is restart-only against restart plus a page-cache drop (dd iflag=nocache on every database file, inside the container): the same read=17155 waited 14–24 ms without the drop and 485–540 ms with it (05-cache-restart-1.txt, 05-cache-restart-2.txt, 05-cache-restart-3.txt; 05-cache-drop-1.txt, 05-cache-drop-2.txt, 05-cache-drop-3.txt). Storage: a USB SSD, 05-storage.txt.
- "I/O Timings for the three processes together": the Buffers on the same node count hit=7 read=17155 (05-cache-drop-1.txt), the whole table, which no single process read alone (Parallel Seq Scan, loops=3), so the counts are the sum over the processes; the timing sits beside them.
- "a table this big doesn't stay in Postgres's 128 MB cache": seen, not explained: the second sum run still shows read=16873 (05-cache-drop-1.txt, 05-cache-drop-2.txt, 05-cache-drop-3.txt, 05-cache-restart-1.txt, 05-cache-restart-2.txt, 05-cache-restart-3.txt).
- "the statement as it was sent": 05-log-lines-full.txt has the literal dates; 05-query-text-revenue.txt has $1 and $2 for the same query.
- "log_analyze measures every statement; the documentation warns": https://www.postgresql.org/docs/19/auto-explain.html (auto_explain.log_analyze: "per-plan-node timing occurs for all statements executed ... extremely negative impact on performance").
- "takes the generic plan unless it costs clearly more than the average custom plan": source: PREPARE, Notes; tested both ways: 05-generic.txt (generic after five 'delivered') and 05-generic-pending-first.txt (never generic when the first run was cheap).
- auto_explain settings with ALTER SYSTEM and pg_reload_conf apply to new connections: 05-auto-explain-set.txt, then plans logged from pgbench's connections in 05-auto-explain-log.txt. All reset afterwards: 05-auto-explain-reset.txt (SHOW session_preload_libraries empty in a new connection).

# Practical 3

Walked on fzv-pg-explain-in-depth-p3: a new container, P0, P1 and P2 replayed as written (/tmp/fzv-pg-explain-in-depth/replay3.sh: 11/11, 9/9, 13/13), then P3's commands in order (/tmp/fzv-pg-explain-in-depth/walk4.sh). Checker before: 30-check-p3-before.txt (4/14); after: 30-check-p3.txt (14/14).

- 963, 15.982914 (16 a second): 30-t2-run-before.txt
- 60 seconds, 4 connections, weights 60/38/2: the command in 30-t2-run-before.txt
- 568, 218591, 384.8, 17, 18682, 1098.9, 378, 1404, 3.7: 30-t2-top-before.txt
- 1.1 s: 30-t2-top-before.txt (1098.9 ms)
- 250 ms: 30-t1-after-restart.txt
- 349.296 ms, 1099.316 ms, 22756, 19: 30-t3-log-grep.txt
- 118.578 ms, 66666, 72.957..103.361: 30-t3-explain-login.txt (second run)
- 414.293 ms, 666054: 30-t3-explain-daily.txt (second run)
- 1,099 ms: 30-t3-log-grep.txt (1099.316)
- 1,838 ≈ 612.67 × 3   30-t3-explain-daily.txt (11 November); rows=1838.00 in 30-t4-same-answer.txt (7 November)
- 11 November: '2026-11-11' in 30-t3-explain-daily.txt (2026-11-30 − 19 days); 7 November: '2026-11-07' in 30-t4-same-answer.txt (− 23)
- 23: 30-t4-same-answer.txt (date '2026-11-30' - 23); the checker uses the same value (APP_VALUES in tools/lab)
- 1920715, 10 and 11 November: 30-t4-break.txt
- 0.118 ms: 30-t4-login-index.txt (second run)
- 2.361 ms: 30-t4-same-answer.txt (second run)
- 20, 1663, 155: 30-t4-same-answer.txt
- 168009, 2801.289051: 30-t4-run-after.txt
- 63474, 59141, 0.9, 101167, 16866, 0.2, 3368, 7837, 2.3: 30-t4-top-after.txt
- 14 checks: 30-check-p3.txt
- 60%: example: the weight in -f file@60, explained in the flags table

Claims:
- "nothing counts until the library is loaded when the server starts": 30-t1-before-restart.txt (CREATE EXTENSION works, the view errors); 30-t1-after-restart.txt (count 0, no error) after docker restart.
- "ALTER SYSTEM writes a setting to a file in the data directory": source: https://www.postgresql.org/docs/19/sql-altersystem.html (postgresql.auto.conf in the data directory); it survived docker restart in 30-t1-after-restart.txt (the view answers).
- "A pgbench transaction here is one run of one file": source: https://www.postgresql.org/docs/19/pgbench.html (each transaction runs one script chosen by weight); per-script counts add up: 568 + 378 + 17 = 963.
- "The planner had already worked out lower('User' || 22756 ...) once": the Filter shows 'user22756@example.com'::text in 30-t3-explain-login.txt.
- "In the app it ran alongside three other connections, most of them running the login's full scan": logins were 568 of 963 runs and 218,591 of 238,677 ms (238,677 = 218,591 + 18,682 + 1,404, 30-t2-top-before.txt); -c 4 in 30-t2-run-before.txt, logins 59% of runs (568 of 963); seen, not measured per connection; the page says what differed, not that this alone explains the 685 ms.
- "the expression must give the same result every time; this one doesn't": the error in 30-t4-break.txt; the same row gives two dates under two TimeZone settings in 30-t4-break.txt (and 05-timezone.txt).
- "Both versions for 23 gave the same three rows": 30-t4-same-answer.txt.
- Log searches: at task 3 the log held only the workload's lines; by the time they were captured, the walk's later statements (CREATE INDEX, EXPLAIN of the daily report) had been logged too, so 30-t3-log-grep.txt runs the same searches with --until set to just after the workload's last logged line (16:38:43.411). The walk itself took its statements from the log at task 3 with the same greps (walk4.sh).

Practical 3 and lesson 5, review fixes:
- 3.7 ms: 30-t2-top-before.txt (My orders, before); 0.9 ms: 30-t4-top-after.txt (after); my-orders.sql was not changed in the walk (30-t4-* change only the index and daily-report.sql)
- 347.168 ms: 30-t4-daily-before-23.txt (the original daily report for - 23, second run, measured on the walk container after task 4's app run, with the original query; nothing on orders had changed: the only index added is on customers)
- 500,000 ≈ 208,333 × 2.4   rows=208333 in 05-generic.txt; 2.4 as in Lesson 4
- the checker's second day (30 October, - 31): an order sits at exactly midnight on 31 October: 30-midnight.txt; a BETWEEN rewrite counts it and fails the check. Tested on copies of the walk workspace: unchanged file, a ::date rewrite with a trailing comment, a BETWEEN rewrite, login by id, a report with no numbers (all as expected); 30-check-p3.txt is the walk's files, 14/14.
- "The same slowed My orders": seen, not measured per connection: its mean fell (30-t2-top-before.txt, 30-t4-top-after.txt) with its query and index unchanged; the only change between the two runs was the two fixes.
- "more pages already in Postgres's cache" (P3 task 4 lead-in): the first node's Buffers in 30-t4-daily-before-23.txt against 30-t3-explain-daily.txt (second runs: read= is lower in the later run)

Whole-course review fixes:
- 495 = 17,162 − 16,667   16,667: 01-table-sizes.txt; 17,162: hit=16273 read=889 in 20-session.txt (64 MB Seq Scan)
- 495 ≈ 59,395 / 120   UPDATE 59395 in 04p-backlog-update.txt; 120 rows a page as in lesson 1 (2,000,000 / 16,667)
- 120 ≈ 2,000,000 / 16,667
- "VACUUM frees the old versions' space for reuse but keeps the pages": source: https://www.postgresql.org/docs/19/routine-vacuuming.html (plain VACUUM makes space available for re-use; it is not returned to the operating system except at the end of the table); seen: 17,162 pages after VACUUM ANALYZE in 20-session.txt
- checker days 23, 31, 30: 30-midnight.txt; a > rewrite and a <= rewrite both fail, the walk's files pass 14/14 (30-check-p3.txt)

## Lab script retrofit (2026-11-25)

Walks on new containers fzv-pg-explain-in-depth-w0..w8 (w0 P0, w1 P1, w2 and w5 P2 with cities first, w3 P3, w4 P0's setup rerun, w6 P2 in the page's order, w7 reset p3, w8 reset with EXPLAIN_VOLUME unset) (EXPLAIN_DB / EXPLAIN_VOLUME set to the scratch names; the pages show explain-db / explain-data and a /home/you path in place of the scratch workspace):
- P0 setup output (page, task 1): 40-p0-setup.txt, rerun on fzv-pg-explain-in-depth-w9 with the labels (1 min 10 s in all; INSERT 0 2000000 in 58,604 ms); earlier runs on w0 and w4 took 1 min 12 s
- setup waits for the real server: 40-p0-ready-lines.txt (the first "ready" line is the init server, on the Unix socket only; the TCP listen lines come with the second start)
- "a temporary server that listens only inside the container": 40-entrypoint-listen.txt (the image's docker-entrypoint.sh line 297 starts it with listen_addresses empty)
- P0 tasks 2-3 still as on the page: 40-p0-t2-plans.txt (Heap Blocks: exact=7, top Buffers hit=10 read=3), 40-p0-t3-breakit.txt (0, then 7); \dt+ sizes: 40-p0-dt.txt
- setup run twice keeps everything: 40-p0-setup-again.txt, then 40-p0-check.txt 11/11 (the index from task 2 still there)
- reset from a broken Break it, with the labelled script, on w11: 40-broken-delete.txt (DELETE outside BEGIN: 9/11), 40-broken-reset-no.txt (answering n removes nothing), 40-broken-reset-p1.txt (1 min 12 s; volume create and docker run with the label), 40-broken-after.txt (11/11, the notes file in sql/ kept, the volume labelled). Reset with EXPLAIN_VOLUME unset recreating the same volume was walked on w8 with the script before labels (its captures were replaced by these)
- reset p1 "about 1¼ minutes": 1 min 12 s (40-broken-reset-p1.txt), 1 min 13 s (46-labelled-reset-p1.txt), 1 min 12 s (41-p1-reset.txt)
- P1 from reset p1: 41-p1-walk.txt (196 ms; 0.129 ms; lower(): 813 ms), 41-p1-check.txt 9/9; the Seq Scan's estimate was rows=25417 against the page's 25833 (ANALYZE samples), hence "yours may differ a little"
- reset p2 "about 1½ minutes": 1 min 30 s (42-p2-reset.txt)
- P2 from reset p2: 42-p2-t1.txt, 42-p2-t2.txt, 42-p2-t3.txt, 42-p2-check.txt 13/13
- no automatic ANALYZE of customers after setup p2: 42-p2-stats-after-setup.txt and 42-p2-autoanalyze-wait.txt (2 min 36 s later; autovacuum_naptime 1min; last_autoanalyze 04:20:08 is from loading the shop, before cities.sql's VACUUM ANALYZE at 04:21:03)
- update: 44-update.txt (an old copy without p3 says ./lab update; after update it is the same file as tools/lab and knows p3); listing: 44-listing.txt; setup p1: 44-setup-p1.txt
- P3 from reset p3 (cities loaded before P2's task 1, the order since changed): 43-*.txt. Reset p3 1 min 42 s (43-p3-reset.txt); the first try failed at fetching sql/app/ (no such folder: fixed with curl --create-dirs; that capture was replaced by the rerun). 43-p3-check-before.txt is 8/14 because report.md was left by the failed try (reset keeps files); 43-p3-check.txt 14/14; 43-p3-setup-keeps.txt (setup p3 kept the edited daily-report.sql)
- "A second walk-through on the same Pi gave 15 and 3,512": 43-t2-run-before.txt (tps = 15.264364), 43-t4-run-after.txt (tps = 3511.811517); the same story otherwise: 43-t2-top-before.txt, 43-t3-*, 43-t4-*
- cities loaded before task 1 (the first order tried, then dropped): 42-p2-t1.txt and 42-p2-t1-again.txt (customers 3,974 pages, Seq Scan cost 5974; Hash Join second run 1,372 ms and 701 ms, with written= from the pages the UPDATEs dirtied). Hence ./lab setup p2 at the start of task 2.
- P2 re-walked in the page's order (reset p2 1 min 28 s, 45-p2-reset.txt): task 1 45-p2-t1.txt (Seq Scan on customers cost 3860, exact=16187, rows=59606.00, Hash Join 528 ms on the second run; after VACUUM ANALYZE a Nested Loop, 2.2 ms); setup p2 45-p2-setup.txt; task 2 45-p2-t2.txt (rows=446; Nested Loop 434-474 ms; after ANALYZE rows=3517, Parallel Hash Join 496-540 ms: slower); task 3 45-p2-t3.txt (7.5 s, then HashAggregate 12313kB, 2.4 s; 4MB in a new session); 45-p2-check.txt 13/13; no autoanalyze of customers after setup p2: 45-p2-stats.txt (last_autoanalyze 05:33:32 is from loading the shop)
- 200 = 3/30,000 × 2,000,000; 333 ≈ 5/30,000 × 2,000,000 (P2 task 1, the other walks' rows=)
- "may differ a little" (P2 intro): rows= in the three P2 walks: 60134 / 58899 / 59654 (task 1), 533 / 200 / 333 (after VACUUM ANALYZE), 440 / 422 / 446 (Berlin), 3389 / 3572 / 3517, 178819 / 175412 / 185257; in that order the walks are 20-* and 04p-* (the page), 42-p2-t1.txt / 42-p2-t2.txt / 42-p2-t3.txt, 45-p2-t1.txt / 45-p2-t2.txt / 45-p2-t3.txt
- reset p3 in the page's order: 45-p3-reset.txt (1 min 37 s; cities after P2's VACUUM ANALYZE orders, before CREATE STATISTICS); then check p2 13/13 (45-p3-reset-check-p2.txt), check p3 7/14, only P3's own tasks failing (45-p3-reset-check-p3.txt)
- reset times on the pages: p1 1¼ min (1:12, 1:12, 1:13), p2 1½ min (1:28, 1:29, 1:30), p3 1¾ min (1:37, 1:42): 40-broken-reset-p1.txt, 41-p1-reset.txt; 42-p2-reset.txt, 45-p2-reset.txt and the w5 reset (1:29, not saved: its output went to the terminal); 45-p3-reset.txt, 43-p3-reset.txt

Labels (2026-11-25, after the retrofit checkpoint):
- setup labels the container and the volume: 40-p0-setup.txt (docker volume create --label, docker run --label), 46-labels.txt ({"fromzero.course":"pg-explain-in-depth"} on both)
- a labelled lab still resets: 46-labelled-reset-p1.txt (1 min 13 s), 46-labelled-after.txt (11/11)
- reset refuses an unlabelled container and removes nothing: 46-plain-run.txt (a plain postgres:19.0 named explain-db, an anonymous volume), 46-plain-reset.txt, 46-plain-after.txt (still up, its volume still there)
- a container made by the old P0 (explain-db on explain-data, no labels): 46-oldp0-run.txt, 46-oldp0-reset.txt (refused, nothing removed), 46-oldp0-rename-setup.txt (after docker rename, setup refuses the unlabelled explain-data), 46-oldp0-setup-2.txt and 46-oldp0-after.txt (EXPLAIN_VOLUME=explain-data-2 builds a labelled lab beside the kept one; 9/11 before task 2's index)
- the refusal messages after the review: 46-oldp0-reset.txt ("./lab reset p1 again", "made by hand ... or by an older ./lab"), 46-oldp0-rename-setup.txt (remove the container that uses the volume first), 46-oldp0-remove-advice.txt (docker ps -a --filter volume=explain-data names explain-db-old)

Quiet setup (2026-11-25, after the labels checkpoint):
- the page blocks of setup p0, p2, p3 (default names explain-db / explain-data, scratch folder /tmp/fzv-pg-explain-in-depth/d0, the final script): 48-default-setup-p0.txt (start 5 s, load 65 s), 48-default-setup-p2.txt (6 s), 48-default-setup-p3.txt
- the earlier verbose captures (40-p0-setup.txt etc.) are from the script before this change; no page quotes them now. 47-setup-p0-quiet.txt, -again, -fail, -after-fail, -verbose and 47-setup-p2.txt are from the script before the review fixes (no time on the start line; 47-setup-p2.txt still said "about 10 s"): they show the behaviour, not the page's exact lines
- "a few seconds" (container start): 5 s (48-default-setup-p0.txt, 47-reset-p1.txt)
- "about a minute" (shop load): 62 s (47-setup-p0-quiet.txt), 64 s (47-setup-p0-after-fail.txt), 65 s (48-default-setup-p0.txt), 67 s (47-reset-p1.txt), 68 s (the first reset p1, replaced)
- cities.sql "a few seconds": 6 s (47-setup-p2.txt, 48-default-setup-p2.txt), 7 s (an earlier default-name run, replaced)
- run again keeps everything: 47-setup-p0-again.txt, 47-setup-p3-again.txt
- lab.log holds every command, the looking ones (docker inspect, the SELECTs) included: 48-lab-log.txt (a ==== header per ./lab run)
- -v shows each command and its output live: 47-setup-p0-verbose.txt (last line "(all of it is also in lab.log)")
- a failing step: 47-setup-p0-fail.txt (LAB_BOOK at a port with no book: the curl command, curl's own error line, where lab.log is; exit 1), then 47-setup-p0-after-fail.txt (the same ./lab setup p0 keeps the container and goes on). No port or name clash is possible here: setup publishes no port, and keeps a container of that name instead of running a second
- a step that hangs without printing stops at its timeout: 49-run-timeout.txt (sleep 30 with timeout 3: exit 124 after 3.2 s, no process left)
- reset p1: 47-reset-p1.txt (1 min 16 s), 47-reset-p1-check-p0.txt 11/11; the first quiet reset took 1 min 18 s. "about 1¼ minutes" still holds (1:12-1:18)
- reset p3 with the final script: 49-reset-p3.txt (1 min 42 s, "about 1¾ minutes" still holds; p2's solutions 8 s, cities.sql 7 s on its own line; then check p2 13/13). A run before the timing fix took 1 min 47 s and said 1 s for p2's solutions (only the statements after setup): fixed by adding up the statements' own time
