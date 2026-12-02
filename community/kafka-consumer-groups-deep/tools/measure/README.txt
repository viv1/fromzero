The programs behind the course's captures (not pages of the course; source only, nothing compiled here).
Copy them next to ./run in a workspace made by ./lab setup p0 (KCG_PREFIX=fzv-... for a measuring cluster).

  Committer.java   the measuring consumer of lessons 3 and 4: modes auto|after|before|manual|async (see its header)
  CommitterR.java  the same, carrying on after a failed commit (lesson 4, max.poll.interval.ms)
  count.py         per partition: lines, duplicates, missing (gaps between the lowest and highest offset seen)
  gaps.py          gaps between commitTimestamps of partition 0 in a __consumer_offsets dump (lesson 3)
  run-ts           ./run with a time on each of the Kafka client's own log lines
  Watcher.java     Practical 0's solution, used by lessons 2 and 4 as an ordinary member
  Slow.java        Watcher sleeping 10 ms per record (lesson 2; also captures/01-slow-source.txt)
  Hash.java        group.id -> __consumer_offsets partition (lesson 2; also captures/02-hash-source.txt)
  drivers/         the scripts that ran them, named <capture prefix>-<script>. A capture's first line gives the bare name:
                     dead.sh, static.sh, state.sh = 04-r2a-*     miss.sh = 05-walk2-p1-miss.sh
                     drive.py, analyze.py, ctrlc.py = r3-* (captures 02-r3-, 04-r3-, 00-r3-, 00-r4-)
                     00-walk2-p0-ctrlc.py is the first Ctrl-C test; 02-r2-, 03-r2-, 03-r3-, 04-r2b-: the rest
  sink/OrderSink.java (05-*) is Practical 1's solution and Hash/Slow/Watcher above are on pages or in captures/ too.
