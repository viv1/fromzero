# Evidence

Where each number and claim the captures don't show as written comes from. Measured on the machine this course was
written on (macOS, Docker Desktop 4.27.2 with Engine 25.0.3, 11 CPUs and 8 GB for the Docker VM), Redis 8.10.3 from the official image.

# Front page
- Go 1.21 or newer: source: https://go.dev/doc/toolchain
- 50 writes, 0 after the kill, 50 after docker stop: 02-kill-default.txt, 03-stop-default.txt
- 467 writes lost = 2539 - 2072: 15-save10-kill.txt

# Lesson 1
- 50 keys before the kill, 0 after: 02-kill-default.txt
- the default rules had not saved before the kill: rdb_saves:0 and rdb_changes_since_last_save:50 just before it, and /data empty after it: 02-kill-default.txt
- why the rules didn't fire: 50 changes < 100 (rule "300 100"), < 10000 (rule "60 10000"), and "3600 1" needs an hour: 01-defaults.txt
- docker stop saves: "Saving the final RDB snapshot before exiting." then "DB saved on disk": 04-stop-logs.txt; 50 keys back: 03-stop-default.txt
- docker stop waits 10 s, then sends SIGKILL: source: https://docs.docker.com/reference/cli/docker/container/stop/
- SIGKILL can't be caught, so nothing runs: source: man 7 signal, https://man7.org/linux/man-pages/man7/signal.7.html
- write() returns once the data is in the kernel's page cache; fsync() waits for the device: source: man 2 fsync, https://man7.org/linux/man-pages/man2/fsync.2.html
- the default config values (save 3600 1 300 100 60 10000, appendonly no, appendfsync everysec, dir /data): 01-defaults.txt
- 3600 = 60 × 60
- 300 = 5 × 60

# Lesson 2
- save 10 1 in the measuring instance: example: the rule P0 uses; it is the config in 15-save10-kill.txt's container
- rdb_changes_since_last_save 462 just before the kill; last acknowledged 2539; 2072 after restart: 15-save10-kill.txt
- 467 = 2539 - 2072
- 5 = 467 - 462: the writes acknowledged between reading INFO and the kill (the same gap, 4, in three more runs: 74/78, 433/437, 895/899, measured with the same writer; not saved as captures): the INFO line and the kill are two commands
- about 100 writes a second: example: the writer's default -rate 100
- 1,000,000 keys, 152.17M used memory, 35,777,608 bytes written (≈ 36 MB), BGSAVE took under a second (started 07:14:58.146, done 07:14:58.555): 10-populate.txt, 11-bgsave-1m.txt
- 0.41 ≈ 58.555 - 58.146
- latest_fork_usec 2513 (2.5 ms) at 1,000,000 keys: 12-fork-1m.txt
- 2.5 ≈ 2513 / 1000
- latest_fork_usec 6429 (6.4 ms) at 5,000,000 keys and 770.93M, no writes: CoW 1 MB: 13-bgsave-5m-idle.txt
- 6.4 ≈ 6429 / 1000
- with a benchmark overwriting random keys during the save: 3,990,605 keys and 633.59M before, CoW peak 690 MB, current 626 MB, latest_fork_usec 24647: 14-bgsave-4m-writes.txt
- the CoW difference (1 MB vs 690 MB) comes from the writes: same Redis; between the two, the dataset was rebuilt with redis-benchmark values (not captured), then written to during the save; idle saves copy ~1 MB either way: 13-bgsave-5m-idle.txt vs 14-bgsave-4m-writes.txt
- 24.6 ≈ 24647 / 1000
- SAVE took 2.500 s; a PING sent 0.5 s into it took 1.993 s; a PING alone takes 0.121 s (most of it is docker exec): 18-save-blocks.txt, 19-ping-baseline.txt
- 4,445,566 keys during the SAVE: 18-save-blocks.txt
- MISCONF error text, rdb_last_bgsave_status:err, "Permission denied": 16-misconf.txt; recovery: 17-misconf-fixed.txt
- redis-check-rdb output: 20-check-rdb.txt
- the child writes to temp-<pid>.rdb and renames it to dump.rdb when done: the temp name in 16-misconf.txt ("temp-55.rdb"); the rename: source: https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/ ("How it works")
- Redis retries a failed background save after 5 s: source: CONFIG_BGSAVE_RETRY_DELAY in src/server.h, https://github.com/redis/redis/blob/8.10.3/src/server.h 
- 830: example: the change count in the animation
- the up-to-twice-the-memory rule: example: a worst case, from copy-on-write copying every page (690 MB for 634 MB in 14)

# Practical 0
- Go 1.21 or newer: Go 1.21 is the first release that downloads a newer toolchain a module asks for: source: https://go.dev/doc/toolchain
- port 6390: the lab script's default (REDIS_PORT in tools/lab); 6379 is Redis's default port: source: https://redis.io/docs/latest/operate/oss_and_stack/management/config/
- setup output: 30-setup-p0.txt; kept on a second run: 31-setup-p0-again.txt
- go-redis retries 3 times by default (MaxRetries: "Default is 3 retries; -1 (not 0) disables retries"): source: https://pkg.go.dev/github.com/redis/go-redis/v9#Options
- about 100 writes a second, 20 seconds, 20 to 30 seconds: example: the writer's default rate and the times the page asks for
- 467 = 2539 - 2072; 462 predicted: 15-save10-kill.txt
- "anything from a handful to about 1,000": example: with save 10 1 at 100 writes a second, a save happens a little over every 10 s, so 10 s × 100 = 1,000 writes at most, more or less a save's own duration
- 1,000 = 10 × 100
- MISCONF text: 40-walk-p0-14-writer-misconf.txt; log lines: 40-walk-p0-16-logs.txt; INFO fields: 40-walk-p0-15-info-bgsave.txt; ok again after chmod 755: 17-misconf-fixed.txt
- 5 to 10 seconds: CONFIG_BGSAVE_RETRY_DELAY 5 (lesson 2), and the next rule check; 17-misconf-fixed.txt shows ok again after the fix (not timed)
- /data is 755, owned by redis, in the image: 22-data-perms.txt
- Go 1.22.1 switching to the 1.26 toolchain: 40-walk-p0-03-go-get.txt; the first go run's pause while it downloads: seen in the walk-through (its output was not saved)
- the log line "1 changes in 10 seconds. Saving...": 23-saving-log.txt; it prints the rule's numbers: source: serverLog(..., sp->changes, sp->seconds) in https://github.com/redis/redis/blob/8.10.3/src/server.c
- 4,261,469 keys at the fork: 14-bgsave-4m-writes.txt ("BGSAVE done, 4261469 keys saved")
- docker restart with save "" loses the key: 35-restart-no-rules.txt (377 before, empty after)
- 15 checks all passing after the tasks: 36-check-p0-pass.txt

# Lesson 3
- appendonly yes creates appendonlydir/ with a base .rdb, an incr .aof and a manifest; their contents: 50-aof-files.txt
- the incr file holds each write as a command in Redis's protocol (RESP), SELECT first: 50-aof-files.txt
- 100,000 INCRs made the incr file 2,600,111 bytes; GET writes 100002: 51-aof-rewrite.txt
- 26 = 4 + 4 + 6 + 4 + 8 (bytes of one INCR in RESP: "*2\r\n", "$4\r\n", "INCR\r\n", "$6\r\n", "writes\r\n"); 2600111 = 100000 * 26 + 111 (111 bytes already there, 50-aof-files.txt)
- 2.6 ≈ 2600111 / 1000000: MB
- BGREWRITEAOF: base 121 bytes, incr 0, manifest seq 2, startoffset 100003; log lines (fork, temp file, rename, history files removed): 51-aof-rewrite.txt
- auto-aof-rewrite-percentage 100, auto-aof-rewrite-min-size 67108864 (64 MB), aof-use-rdb-preamble yes, aof-load-truncated yes: 51-aof-rewrite.txt
- 64 = 67108864 / 1024 / 1024: MB
- what the two auto-rewrite settings mean ("grows by the specified percentage" over the size after the last rewrite; a minimal size): source: redis.conf, https://github.com/redis/redis/blob/8.10.3/redis.conf
- kill under each appendfsync policy, writer at 1,000 a second, kill after 10 s: lost 0 in all six runs; one run (always) had 9216 after the restart for 9215 acknowledged: 52-aof-kill-loss.txt
- why 0: Redis writes the AOF buffer to the file "before replying to the client" (aof.c, comment above flushAppendOnlyFile and feedAppendOnlyFile): source: https://github.com/redis/redis/blob/8.10.3/src/aof.c; the write() lands in the page cache, which a process kill doesn't touch (lesson 1); tested: 0 lost under appendfsync no, which never fsyncs, rules out fsync as the reason (52-aof-kill-loss.txt)
- why +1: the 9216th INCR was in the file but its reply never reached the writer, which saw EOF: 52-aof-kill-loss.txt (last acknowledged 9215, GET 9216)
- SET throughput, redis-benchmark in the container, 1 client: off 26,976; always 3,296; everysec 26,116; no 25,813 requests a second; 50 clients: off 342,466; always 77,882; everysec 318,471; no 341,297: 53-fsync-cost.txt
- 8 ≈ 26116 / 3296: "about 8 times" (7.9)
- 4 ≈ 318471 / 77882: "about 4 times" (4.1)
- with 50 clients "always" does better per write because one fsync covers a batch: source: https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/ ("How durable is the append only file?"); and aof.c writes and fsyncs once per event-loop pass, before the replies of all clients served in it
- machine-crash loss per policy: always: "Very very slow, very safe"; everysec: "you may lose 1 second of data"; no: "Normally Linux will flush data every 30 seconds": source: https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/ (How durable is the append only file?)
- the kernel in the Docker VM: dirty_expire_centisecs 3000 (30 s), dirty_writeback_centisecs 1500: 73-host-settings.txt
- 30 = 3000 / 100: dirty_expire_centisecs in seconds
- up to 2 seconds with everysec when an fsync is still running: aof.c postpones the write for "less than two seconds", then writes anyway, logs "Asynchronous AOF fsync is taking too long (disk is busy?)" and adds 1 to aof_delayed_fsync: source: https://github.com/redis/redis/blob/8.10.3/src/aof.c (flushAppendOnlyFile)
- the fsync for everysec runs in a background thread: source: persistence docs, "AOF advantages"
- no-appendfsync-on-rewrite (default no; yes can lose up to 30 s of log during a rewrite): source: redis.conf 8.10.3
- INFO fields aof_enabled, aof_rewrite_in_progress, aof_last_bgrewrite_status, aof_last_write_status, aof_current_size, aof_base_size: 51-aof-rewrite.txt; aof_delayed_fsync: 73-host-settings.txt
- 10 s, 1,000 a second: example: the measuring writer's settings in 52-aof-kill-loss.txt

# Lesson 4
- with appendonly yes Redis loads the AOF, not dump.rdb: source: persistence docs, "Interactions between AOF and RDB persistence"; seen: 65-switch-on-aof.txt (dump.rdb of 22,095 bytes present, 0 keys loaded)
- turning AOF on by restarting with appendonly yes: 1000 keys before, DBSIZE 0 after, a new empty base created "on server start": 65-switch-on-aof.txt
- CONFIG SET appendonly yes first: a rewrite writes the dataset into the AOF; after a restart with appendonly yes, 1000 keys: 66-switch-on-aof-live.txt; procedure and the wait for aof_rewrite_in_progress/aof_rewrite_scheduled 0: source: persistence docs, "How I can switch to AOF, if I'm currently using dump.rdb snapshots?"
- dataset for restart times: 5,000,000 SETs of 100-byte values on random keys, 3,160,831 keys, 506.01M: 60-load-populate.txt
- restart times: incr with 5,000,000 commands (720,000,023 bytes): 4.164 s and 3.854 s loaded, 4.46/4.09 s to the first PONG: 61-load-aof-incr.txt
- 720 ≈ 720000023 / 1000000: MB
- 144 ≈ 720000023 / 5000000: bytes per SET
- after BGREWRITEAOF with the RDB preamble: base 379,299,818 bytes; 1.540 s and 1.366 s; 1.78/1.65 s to PONG: 62-load-aof-preamble.txt
- after BGREWRITEAOF with aof-use-rdb-preamble no: base .aof 455,159,687 bytes; 2.261 s and 2.145 s; 2.48/2.33 s: 63-load-aof-nopreamble.txt
- dump.rdb only (appendonly no): 379,299,818 bytes; 1.489 s and 1.526 s; 1.71/1.70 s: 64-load-rdb.txt
- 379 = 379299818 / 1000000; 455 = 455159687 / 1000000 (MB)
- replay time follows the number of commands, not keys: 5,000,000 commands about 4 s (61-load-aof-incr.txt), 3,160,831 commands, one per key, about 2.2 s (63-load-aof-nopreamble.txt): same dataset, only the number of commands changed
- the rewrite cut the restart from about 4 s to about 1.5 s: 61-load-aof-incr.txt vs 62-load-aof-preamble.txt
- while it loads, Redis answers every command with "LOADING Redis is loading the dataset in memory": 67-loading.txt
- vm.overcommit_memory = 1, THP never: source: https://redis.io/docs/latest/operate/oss_and_stack/management/admin/ (Redis setup tips > Linux)
- why overcommit matters for fork: the child could in principle need a copy of every page, and with overcommit_memory 0 the kernel may refuse the fork when free memory looks too small: source: https://redis.io/docs/latest/develop/get-started/faq/ ("Background saving fails with a fork() error on Linux?") and https://www.kernel.org/doc/Documentation/vm/overcommit-accounting; not reproduced here (Docker Desktop's VM already has 1)
- Docker Desktop's VM: overcommit_memory 1, THP [always], kernel 6.6.12-linuxkit; Redis warned only about authentication: 73-host-settings.txt
- Redis turns THP off for its own process: disable-thp yes, THP_enabled 0 in /proc/1/status, while the VM's THP is [always]: 75-thp-status.txt
- truncated tail: 1000 INCRs, cut 3 bytes, Redis started with "short read", "Truncating the AOF ... at offset 25997", "loaded anyway because aof-load-truncated is enabled"; GET 999: 70-aof-truncated.txt
- 999 = 1000 - 1: the cut command
- damage in the middle (offset 10007): "Bad file format ... at offset 10007", the container exited: 71-aof-corrupt.txt
- 10007 = 23 + 26 × 384: the SELECT is 23 bytes, each INCR 26 (lesson 3)
- redis-check-aof: ok_up_to=10007, diff=16016; --fix shrank the file to 10007 bytes; GET writes 384 after: 71-aof-corrupt.txt, 72-aof-fix.txt
- 616 = 1000 - 384; 16016 = 26023 - 10007
- aof-load-corrupt-tail-max-size: suggested in the error message (71-aof-corrupt.txt), default 0 (72-aof-fix.txt), "Setting this to 0 (default) disables automatic recovery from corruption": source: redis.conf 8.10.3
- redis-check-aof --fix discards everything from the bad part to the end: source: persistence docs, "What should I do if my AOF gets corrupted?"; seen: 72-aof-fix.txt
- backups: dump.rdb is safe to copy while running (renamed into place): source: persistence docs, "Backing up Redis data"; AOF: copy appenddirname with auto-aof-rewrite-percentage 0 and no rewrite in progress: source: same page, "Backing up AOF persistence"
- the BACKUP command family in Redis 8.10: source: same page, "Online backups with the BACKUP command family" (not tried in this course)
- the choosing table's costs: 8 times fewer writes a second per client with always (lesson 3, 53-fsync-cost.txt); restart times above
- 5 minutes, 1 second: example: the choosing table's figures, from the save rules' and everysec's own numbers

- 130 MB and 60 MB: example: made-up sizes for Check yourself 3; 130 > 120 = 2 * 60- after the wrong switch, the next snapshot overwrote the old dump.rdb: 22,095 bytes before, 109 bytes 12 s after one SET (save 10 1): 68-switch-overwrites-rdb.txt
- redis-server --check-system: overcommit OK, THP WARNING with the madvise fix text: 74-check-system.txt
- with THP a few writes after a fork copy "almost the whole process memory", "big latency and big memory usage": source: https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/latency/ (Latency induced by transparent huge pages)

# Practical 1
- dataset: 3,000,000 SETs, 1,896,042 keys, 302.21M: 80-p1-config-a.txt
- fewer keys than writes because random keys repeat: -r picks keys at random from 3,000,000; with replacement, about 1 - 1/e = 63 % are distinct; 0.63 × 3,000,000 ≈ 1.9 million: source: https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/benchmarks/ (-r: random keys); the measured 1,896,042 agrees
- 1.9 ≈ 1896042 / 1000000: million keys
- config A (save 10 1): lost 10066, 4550, 4803; restarts 1.08, 1.01, 0.94 s; first run's key had 3 after the restart: 80-p1-config-a.txt
- a snapshot of 1.9M keys took 1.2 s: "Saving..." 10:59:01.105, "terminated with success" 10:59:02.330 (and 1.22 s, 1.11 s for the next two): 80-p1-config-a.txt
- 1.2 ≈ 2.330 - 1.105
- a snapshot still running at the kill counts for nothing: SET marker, BGSAVE, kill 0.3 s later: "Background saving started" with no "DB saved", marker gone after the restart, the temp-<pid>.rdb files of killed saves left in /data: 84-kill-during-save.txt
- config B (everysec): lost 0, 0, 0; restarts 0.94, 1.02, 1.00 s; 25,879.92 SETs/s with 1 client: 81-p1-config-b.txt; switch with CONFIG SET appendonly yes, rewrite 0/0/ok: 81-p1-config-b.txt
- config C (always): lost -1, 0, 0; restarts 1.06, 1.05, 1.06 s; 3,435.01 SETs/s with 1 client: 82-p1-config-c.txt
- 7.5 ≈ 25879.92 / 3435.01: "7.5 here"
- about 1,000 writes a second, 10 seconds, 10,000: example: the harness's defaults (-rate 1000, -for 10s); 10000 = 1000 * 10
- Break it: truncate -3 → short read, Truncating, loaded anyway; garbage → Exited (1), Bad file format; redis-check-aof diff=8; tar backup; --fix shrank 8 bytes; DBSIZE back to 1896053: 83-p1-break.txt
- 8 = 7 + 1: "garbage" and its newline; also 8 = 11458584 - 11458576
- the crashtest solution is the program that produced 80-p1-config-a.txt, 81-p1-config-b.txt and 82-p1-config-c.txt (go vet clean)
- the floor of about 1,200 lost: a snapshot holds the data as at its fork, and took 1.2 s (80-p1-config-a.txt), so at 1,000 writes a second one that finishes just before the kill still misses about 1200 writes
- 1200 = 1.2 * 1000
- 6.6 ≈ 26157.47 / 3957.57: the walk-through's everysec and always benchmarks: 41-walk-p1-everysec-bench.txt, 41-walk-p1-always-bench.txt
- 7 ≈ (6.6 + 7.5) / 2: "about 7 times"
- the log lines short read / Truncating / loaded anyway, the page finds them with grep: 83-p1-break.txt, 70-aof-truncated.txt
