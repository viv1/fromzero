#!/bin/bash
S=~/fromzero/.fz/scratch/kafka-consumer-groups-deep/walk-p1
CAP=~/fromzero/my-guides/kafka-consumer-groups-deep/captures
P=fzv-kafka-consumer-groups-deep-walk1
export KCG_PREFIX=$P; cd $S/ws
T="ms.per.order=30 max.poll.interval.ms=10000"
{ echo "\$ NAME=s1 ./run sink/OrderSink.java sink-slow s1 sink/slow-1.txt $T"; NAME=s1 ./run sink/OrderSink.java sink-slow s1 sink/slow-1.txt $T </dev/null; } > $CAP/05-walk2-p1-slow-fail.txt 2>&1
run() { n=$1 f=$2; c="NAME=$n ./run sink/OrderSink.java sink-slow $n sink/slow-$f.txt $T max.poll.records=100"; { echo "\$ $c"; NAME=$n ./run sink/OrderSink.java sink-slow $n sink/slow-$f.txt $T max.poll.records=100 </dev/null; } > $CAP/05-walk2-p1-slow-$n.txt 2>&1 & }
look() { { echo '$ ./kafka kafka-consumer-groups --describe --group sink-slow'; date +%T.%3N; ./kafka kafka-consumer-groups --describe --group sink-slow; date +%T.%3N; } > $CAP/05-walk2-p1-lag-$1.txt 2>&1; }
run s1 2; sleep $((RANDOM % 5 + 15)); look 1; sleep 10; look 2
run s2 3; run s3 4
sleep 45; look 3
end=$((SECONDS+420))
while [ $SECONDS -lt $end ]; do grep -qE 'processed 0 \(total [1-9]' $CAP/05-walk2-p1-slow-s1.txt && grep -qE 'processed 0 \(total [1-9]' $CAP/05-walk2-p1-slow-s2.txt && grep -qE 'processed 0 \(total [1-9]' $CAP/05-walk2-p1-slow-s3.txt && break; sleep 2; done
sleep 4; look 4
for n in s1 s2 s3; do docker kill -s INT $P-run-$n >/dev/null 2>&1; done
wait
{ echo "\$ cat sink/slow-*.txt | wc -l"; cat sink/slow-*.txt | wc -l; echo "\$ cut -d' ' -f1 sink/slow-*.txt | sort -u | wc -l"; cut -d' ' -f1 sink/slow-*.txt | sort -u | wc -l; } > $CAP/05-walk2-p1-slow-count.txt
