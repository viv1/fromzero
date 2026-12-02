#!/bin/bash
# usage: e4.sh <N> <randmod>
cd ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/measure-7
export KCG_PREFIX=fzv-kafka-consumer-groups-deep-m7
CAP=~/fromzero/my-guides/kafka-consumer-groups-deep/captures
N=$1; M=$2; P=fzv-kafka-consumer-groups-deep-m7-run
for i in 1 2 3; do
  g=mp$N-$i-b
  c1="NAME=$g-w1 timeout -s INT 150 ./run Watcher.java $g w1 auto.offset.reset=earliest"
  c2="NAME=$g-s2 timeout -s INT 150 ./run Committer.java $g s2 after /work/$g-s2.out work.ms=10 auto.offset.reset=earliest max.poll.records=$N"
  c3="NAME=$g-w3 timeout -s INT 150 ./run Watcher.java $g w3 auto.offset.reset=earliest"
  f1=$CAP/04-r2b-mp$N-$i-w1.txt; f2=$CAP/04-r2b-mp$N-$i-s2.txt; f3=$CAP/04-r2b-mp$N-$i-w3.txt
  echo "\$ $c1" > $f1; echo "\$ $c2" > $f2; echo "\$ $c3" > $f3
  eval "$c2" </dev/null >> $f2 2>&1 &
  for k in $(seq 60); do grep -q "polled" $f2 && break; sleep 1; done
  sleep 2
  eval "$c1" </dev/null >> $f1 2>&1 &
  for k in $(seq 60); do grep -q "read " $f1 && break; sleep 1; done
  sleep 3
  sleep $((RANDOM % M))
  eval "$c3" </dev/null >> $f3 2>&1 &
  sleep 20
  for n in w1 s2 w3; do docker kill -s INT $P-$g-$n >/dev/null 2>&1; done
  wait
  echo done $i >> e-mpb$N.log
done
