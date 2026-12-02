#!/bin/bash
# usage: state.sh <group> [cfg...]   (member s2 = Committer, w1/w3 = Watcher)
export KCG_PREFIX=fzv-kafka-consumer-groups-deep-m6
cd "$(dirname "$0")"
g=$1; shift
P=fzv-kafka-consumer-groups-deep-m6-run
NAME=$g-w1 ./run Watcher.java $g w1 auto.offset.reset=earliest "$@" </dev/null > $g-w1.log 2>&1 &
sleep 1
NAME=$g-s2 ./run Committer.java $g s2 after /work/$g-s2.out work.ms=10 auto.offset.reset=earliest "$@" </dev/null > $g-s2.log 2>&1 &
for i in $(seq 90); do
  grep -q " read [1-9]" $g-w1.log && grep -q "polled" $g-s2.log && break; sleep 1
done
sleep $((RANDOM % 6))
echo "start w3:"; date +%T.%3N
( NAME=$g-w3 ./run Watcher.java $g w3 auto.offset.reset=earliest "$@" </dev/null > $g-w3.log 2>&1 & sleep 20; echo "stop w3:"; date +%T.%3N; docker stop -t 10 $P-$g-w3 >/dev/null ) &
w3pid=$!
for r in 1 2; do
for j in $(seq 12); do (date +%T.%3N; ./kafka kafka-consumer-groups --describe --group $g --state 2>&1 | tr -s " \n" " "; date +%T.%3N) | paste -sd" "; done
done
wait $w3pid
echo "--- member logs, assigned/revoked:"
for w in w1 s2 w3; do grep -n "revoked\|assigned" $g-$w.log | cut -c1-120; done | sort -t: -k2
echo "--- stop w1 and s2:"; date +%T.%3N
for w in w1 s2; do docker stop -t 10 $P-$g-$w >/dev/null 2>&1 & done; wait $(jobs -p | tail -2) 2>/dev/null; while docker ps -q --filter name=$P-$g- | grep -q .; do sleep 1; done
date +%T.%3N
./kafka kafka-consumer-groups --describe --group $g --state 2>&1 | tr -s " \n" " "; echo
