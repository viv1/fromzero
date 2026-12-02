#!/bin/bash
# usage: e1.sh <prog> <tag> <timeout1> <timeout2> <extra args for both>
cd ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/measure-7
export KCG_PREFIX=fzv-kafka-consumer-groups-deep-m7
CAP=~/fromzero/my-guides/kafka-consumer-groups-deep/captures
prog=$1; tag=$2; t1=$3; t2=$4; shift 4; extra="$*"; prefix=${5:-}
for i in 1 2 3; do
  g=$tag-$i
  sleep $((RANDOM % 3))
  c1="LOG=info NAME=$g-m1 timeout -s INT $t1 ./run-ts $prog $g m1 after /work/$g-m1.out work.ms=30 max.poll.interval.ms=10000 auto.offset.reset=earliest $extra"
  c2="NAME=$g-m2 timeout -s INT $t2 ./run Watcher.java $g m2 auto.offset.reset=earliest $extra"
  f1=$CAP/04-r2b-$tag-$i-m1.txt; f2=$CAP/04-r2b-$tag-$i-m2.txt
  { echo "\$ $c1"; } > $f1; { echo "\$ $c2"; } > $f2
  eval "$c1" </dev/null >> $f1 2>&1 &
  for k in $(seq 60); do grep -q assigned $f1 && break; sleep 1; done
  sleep $((RANDOM % 6 % 3))
  eval "$c2" </dev/null >> $f2 2>&1 &
  wait
  echo done $i >> e-$tag.log
done
