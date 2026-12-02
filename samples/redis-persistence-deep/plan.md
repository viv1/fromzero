# Plan: Redis Persistence in Depth
shape: deep dive
starting point: used it a bit
goal: choose RDB, AOF or both and an fsync policy for my app, and show by crashing Redis how many writes I'd lose and how long a restart takes
## Lessons
1. Why a restart empties Redis
2. RDB snapshots
3. The append-only file and fsync
4. Persistence in production
## Practicals
0. Your Redis, crashed
1. Prove your setting

## Details

- Title: Redis Persistence in Depth, slug `redis-persistence-deep`. Kept to 4 lessons at the user's request.
- Lesson 1: the problem (all in memory, kill -9 → empty), the two ideas (snapshot, log), then only what they rest on:
  fork, the OS page cache, fsync.
- Lesson 2: fork + copy-on-write, save rules, BGSAVE, loss = everything since the last snapshot, INFO persistence,
  fork cost and fork latency.
- P0: `./lab setup p0` starts the container (plumbing: labelled container + volume, published free port, starting
  redis.conf with persistence off). Learner writes the save rules in redis.conf and a Go writer (numbered writes at a
  steady rate, prints the last acknowledged), kills the container, counts lost writes. Break it: data dir not
  writable → MISCONF.
- Lesson 3: AOF, multi-part AOF (base, incr, manifest), rewrite, appendfsync always/everysec/no; process crash vs
  OS crash (measured: what a docker kill loses under each policy).
- Lesson 4: RDB + AOF together (preamble, which is loaded), restart time vs what is loaded (RDB, preamble, commands),
  host settings for fork (overcommit, THP), truncated
  AOF + redis-check-aof, backups, choosing.
- P1 capstone: the writer + a crash harness measure lost writes and restart time for three configs on a dataset the
  learner sizes; ends with a written choice. Break it: truncated AOF on startup.
- Lab setup D (Docker, official redis image). Language Go, go-redis v9. Setup does: container, volume, port,
  starting redis.conf. Learner does: all persistence config, Go programs, kills, restarts, measurements.
- Limit to state: docker kill kills the process, not the OS; OS-crash loss is not reproducible here and comes from
  the Redis docs, said so.
- Reviewer: on. Batches: lessons 1-2 + P0, then lessons 3-4 + P1.

## Promises
All kept (recorded at the end of batch 2):
- lesson 2: the save rules (promised in lesson 1, "Lesson 2 is about these rules"): kept, lesson 2 "Save rules"
- lesson 3: what a machine crash adds per appendfsync policy (promised in lesson 1, "Page cache and fsync"): kept, lesson 3 table
- lessons 3-4: measure the log's loss and replay (promised in lesson 1, "Two ways"): kept, lesson 3 "What a kill loses now", lesson 4 restart table
- lesson 4: host settings for fork (moved from lesson 2): kept, lesson 4 "What the machine needs for fork"
- P1: measure fsync cost and restart time on your machine (promised in lesson 3 and lesson 4, "measure yours"): kept, P1 tasks 3-4
- P1: crash harness against snapshots, everysec and always (promised in lesson 3, "Try it"): kept, P1 tasks 2-4
