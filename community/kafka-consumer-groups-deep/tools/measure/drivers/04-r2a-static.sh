#!/bin/bash
# usage: static.sh <group>
export KCG_PREFIX=fzv-kafka-consumer-groups-deep-m6
cd "$(dirname "$0")"
g=$1
P=fzv-kafka-consumer-groups-deep-m6-run
for w in w1 w2 w3; do NAME=$g-$w ./run Watcher.java $g $w group.instance.id=$w session.timeout.ms=30000 </dev/null > $g-$w.log 2>&1 & sleep 1; done
for i in $(seq 90); do
  n=0; for w in w1 w2 w3; do grep -q " read [1-9]" $g-$w.log && n=$((n+1)); done
  [ $n = 3 ] && break; sleep 1
done
sleep 4
sleep $((RANDOM % 3))
echo "all read, last lines before kill:"; for w in w1 w2 w3; do tail -1 $g-$w.log; done
date +%T.%3N; docker kill $P-$g-w2
sleep 12
date +%T.%3N; ./kafka kafka-consumer-groups --describe --group $g --members
sleep 28
for w in w1 w3; do docker stop -t 10 $P-$g-$w >/dev/null 2>&1 & done; wait
echo "--- assigned/revoked lines of all members:"
for w in w1 w2 w3; do grep -n "revoked\|assigned" $g-$w.log; done | sort -t: -k2
