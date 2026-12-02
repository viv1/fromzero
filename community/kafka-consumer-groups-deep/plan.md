# Plan: Kafka: Consumer Groups in Depth
shape: deep dive
starting point: used it a bit
goal: explain, with runs I've watched, how a group shares partitions (the coordinator, assignors, static membership), what committing an offset really guarantees (at-least-once, where duplicates and lost messages come from, auto-commit), what happens in a rebalance and why it pauses consumers (eager vs cooperative, and the new consumer group protocol from KIP-848), and how to read lag and tune a group in production (max.poll.interval.ms, session timeouts, what lag tells you)

## Lessons
1. One topic, many readers: why consumer groups exist
2. Who gets which partition: assignment and rebalancing
3. What a commit really guarantees
4. Consumer groups in production

## Practicals
0. Your cluster and a group you can watch
1. Capstone: a consumer you can trust

## Details
- Slug: kafka-consumer-groups-deep. For someone who has produced and consumed messages (console tools, a simple
  client) but never looked inside a consumer group.
- Language: Java, single-file programs run with `java File.java` (no Maven/Gradle); jars in the workspace's `lib/`.
- Lesson 1: the problem (one consumer can't keep up; two consumers each read everything) and the idea (each
  partition gets exactly one reader in the group; a bookmark per partition, the committed offset); then briefly
  what it rests on: partitions, offsets, the poll loop, the group coordinator and `__consumer_offsets`.
- Lesson 2: the coordinator (group.id hashed to a `__consumer_offsets` partition, its leader), the classic
  protocol's join/sync with the leader running the assignor (range, round-robin, sticky, cooperative-sticky),
  static membership (`group.instance.id`), eager vs cooperative rebalancing, the new protocol (KIP-848,
  `group.protocol=consumer`): server-side assignment by heartbeats, no group-wide barrier. Links: KIP-429, KIP-345,
  KIP-848.
- Lesson 3: a commit is a record in `__consumer_offsets` holding the next offset; commit-after-process =
  at-least-once, before = at-most-once; auto-commit inside poll() (`auto.commit.interval.ms`); where duplicates and
  losses come from; commitSync vs commitAsync; `auto.offset.reset`; commits around a rebalance.
- Lesson 4: liveness (heartbeats + `session.timeout.ms` vs `max.poll.interval.ms`), reading lag from
  `kafka-consumer-groups.sh --describe`, group states, `max.poll.records`, timeouts in the new protocol, a
  debugging checklist.
- P0 (after lesson 2): `./lab setup p0` gives the whole environment; Watcher.java logs assigned/revoked partitions
  with timestamps. Tasks (≤5): find the coordinator; members join one at a time on a 6-partition topic; eager vs
  cooperative-sticky pause with a producer running; the same with `group.protocol=consumer`; static restart inside
  the session timeout, no rebalance. Break it: two assignors in one group (the idle 7th member on 6 partitions is shown in lesson 1 instead)
  gets a real broker error. `./lab check p0`.
- Capstone (after lesson 4, covers 3-4): OrderSink.java from an empty folder, processes numbered orders into a
  file. kill -9 mid-batch with auto-commit vs commit-after-process, counting duplicates and missing orders; slow
  processing past `max.poll.interval.ms` (real error); read lag while it catches up and tune. Break it: commit before
  processing, an order disappears. `./lab check p1` counts duplicates and gaps.
- Lab setup D (Docker app containers): 3 `apache/kafka:4.4.0` nodes, KRaft combined controller+broker, heap capped
  at 512 MB, one course network, one volume per node, everything labelled `fromzero.course=kafka-consumer-groups-deep`
  and named `kcg-*`. `./lab setup p0` downloads kafka-clients 4.4.0 + SLF4J jars from Maven Central into `lib/`,
  SHA-256 pinned in the lab script (Maven's SHA-1 cross-checked when pinned), and writes two small scripts: `run`
  (`java -cp 'lib/*' File.java` in `eclipse-temurin:25.0.5.1_2-jdk` on the course network, only the workspace
  mounted, `NAME=w1` names the container kcg-run-w1) and `kafka` (a Kafka CLI tool via `docker exec kcg-1` with
  `--bootstrap-server` added). Workspace: `~/kafka-groups`. Compression jars (zstd, lz4, snappy) left out: the
  course never compresses.
- P0 groups (the checker looks for them): watchers (classic, task 2-3 eager), watchers-coop (task 3),
  watchers-new (consumer protocol, task 4), watchers-static (task 5). Watcher.java contract:
  `./run Watcher.java <group> <name> [config=value ...]`, subscribes to `orders`, prints
  `HH:mm:ss.SSS <name> assigned|revoked|lost [partitions]  now [...]` and once a second `read N from [...]`.
- `KCG_PREFIX` renames everything (verification runs use fzv-kafka-consumer-groups-deep-*); brokers keep the
  network aliases kcg-1..3. Broker data capped: segment 4 MB, retention 8 MB per partition.
- No published ports: every client runs inside the course network (the user confirmed). No --privileged, no
  --network host, no bind mounts outside the workspace, no prune; `./lab reset` removes only labelled things.
- Disk: two images (~0.9 GB) + small volumes; under 1.5 GB in total.
- Verification: everything run in `fzv-kafka-consumer-groups-deep-*` containers, outputs in captures/; lab-walker
  walks each practical; course-reviewer checks each batch.
- Batches: lessons 1-2 + P0; lessons 3-4; the capstone + whole-course review.
- guide.toml: author Vivek Sahu, github viv1 (the user gave them).

## Promises
(none open: the capstone kept all three)
