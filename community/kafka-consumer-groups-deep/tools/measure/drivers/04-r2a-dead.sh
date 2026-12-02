#!/bin/bash
# usage: dead.sh <group> <after-kill-secs> [cfg...]
export KCG_PREFIX=fzv-kafka-consumer-groups-deep-m6
cd "$(dirname "$0")"
g=$1; after=$2; shift 2
P=fzv-kafka-consumer-groups-deep-m6-run
for w in w1 w2 w3; do NAME=$g-$w ./run Watcher.java $g $w "$@" </dev/null > $g-$w.log 2>&1 & sleep 1; done
for i in $(seq 90); do
  n=0; for w in w1 w2 w3; do grep -q " read [1-9]" $g-$w.log && n=$((n+1)); done
  [ $n = 3 ] && break; sleep 1
done
sleep 4
sleep $((RANDOM % ${RW:-3}))
echo "all read, last lines before kill:"; for w in w1 w2 w3; do tail -1 $g-$w.log; done
date +%T.%3N; docker kill $P-$g-w2
sleep $after
for w in w1 w3; do docker stop -t 10 $P-$g-$w >/dev/null 2>&1 & done; wait
echo "--- assigned/revoked lines of all members:"
for w in w1 w2 w3; do grep -n "revoked\|assigned" $g-$w.log; done | sort -t: -k2
echo "--- w2's partitions before kill:"; grep " read [1-9]" $g-w2.log | tail -1
