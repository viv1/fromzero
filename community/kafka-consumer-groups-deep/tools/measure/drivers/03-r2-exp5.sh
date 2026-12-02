#!/bin/bash
cd ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/measure-5
export KCG_PREFIX=fzv-kafka-consumer-groups-deep-m5
CAP=~/fromzero/my-guides/kafka-consumer-groups-deep/captures/03-r2-
for i in 1 2 3; do
  sleep $((RANDOM % 6))
  ./cap.sh s-sync-run-$i "NAME=s-sync-$i timeout -s INT 20 ./run Committer.java s-sync-$i m1 after s-sync-$i.txt work.ms=0"
  ./cap.sh s-sync-stats-$i "grep -o 'in [0-9]* ms' ${CAP}s-sync-run-$i.txt | awk '{print \$2}' | sort -n | awk '{a[NR]=\$1} END {print NR\" commits, min \"a[1]\", median \"a[int((NR+1)/2)]\", max \"a[NR]}'"
  sleep $((RANDOM % 6))
  ./cap.sh s-async-run-$i "NAME=s-async-$i timeout -s INT 20 ./run Committer.java s-async-$i m1 async s-async-$i.txt work.ms=0"
  ./cap.sh s-async-stats-$i "grep -o 'after [0-9]* ms' ${CAP}s-async-run-$i.txt | awk '{print \$2}' | sort -n | awk '{a[NR]=\$1} END {print NR\" commits, min \"a[1]\", median \"a[int((NR+1)/2)]\", max \"a[NR]}'; echo FAILED lines: \$(grep -c FAILED ${CAP}s-async-run-$i.txt)"
done
echo done
