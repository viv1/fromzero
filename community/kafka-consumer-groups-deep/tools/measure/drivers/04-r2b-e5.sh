#!/bin/bash
# usage: e5.sh <i>
cd ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/measure-7
export KCG_PREFIX=fzv-kafka-consumer-groups-deep-m7
CAP=~/fromzero/my-guides/kafka-consumer-groups-deep/captures
i=$1; g=lag-$i; P=fzv-kafka-consumer-groups-deep-m7
cap() { echo "\$ $2" > $CAP/04-r2b-$1.txt; eval "$2" >> $CAP/04-r2b-$1.txt 2>&1; }
bg()  { echo "\$ $2" > $CAP/04-r2b-$1.txt; eval "$2" >> $CAP/04-r2b-$1.txt 2>&1 & }
bg lag-$i-producer "./kafka kafka-producer-perf-test --topic orders --num-records 40000 --throughput 200 --record-size 100 --producer-props partitioner.class=org.apache.kafka.clients.producer.RoundRobinPartitioner </dev/null"
T0=$(date +%s)
sleep 2
bg lag-$i-c1 "NAME=$g-c1 timeout -s TERM 400 ./run Committer.java $g c1 after /work/$g-c1.out work.ms=10 </dev/null"
sleep $((RANDOM % 12))
cap lag-$i-describe-1member "for k in 1 2 3 4 5; do date +%T.%3N; ./kafka kafka-consumer-groups --describe --group $g; sleep 12; done"
bg lag-$i-c2 "NAME=$g-c2 timeout -s TERM 400 ./run Committer.java $g c2 after /work/$g-c2.out work.ms=10 </dev/null"
bg lag-$i-c3 "NAME=$g-c3 timeout -s TERM 400 ./run Committer.java $g c3 after /work/$g-c3.out work.ms=10 </dev/null"
cap lag-$i-describe-3members "for k in 1 2 3 4 5 6; do date +%T.%3N; ./kafka kafka-consumer-groups --describe --group $g; sleep 8; done"
# until producer has run 150 s
while [ $(( $(date +%s) - T0 )) -lt 150 ]; do sleep 1; done
cap lag-$i-stop-producer "date +%T.%3N; docker exec $P-1 pkill -f ProducerPerformance"
cap lag-$i-describe-drain "for k in 1 2 3 4 5 6; do date +%T.%3N; ./kafka kafka-consumer-groups --describe --group $g; sleep 2; done"
cap lag-$i-stop-members "docker stop -t 15 $P-run-$g-c1 $P-run-$g-c2 $P-run-$g-c3"
cap lag-$i-describe-final "./kafka kafka-consumer-groups --describe --group $g"
cap lag-$i-describe-state "./kafka kafka-consumer-groups --describe --group $g --state"
echo done $i >> e-lag.log
