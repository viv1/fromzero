#!/bin/bash
# 03-r3-c-auto: 3 runs of Committer (auto commit), commit records, gaps. Run from the scratch folder.
export KCG_PREFIX=fzv-kafka-consumer-groups-deep-m12
CAP=~/fromzero/my-guides/kafka-consumer-groups-deep/captures
for i in 1 2 3; do
  sleep $((RANDOM % 6))
  { echo "\$ NAME=c-auto2-$i timeout -s INT 50 ./run Committer.java c-auto2-$i m1 auto c-auto2-$i.txt work.ms=0"
    NAME=c-auto2-$i timeout -s INT 50 ./run Committer.java c-auto2-$i m1 auto c-auto2-$i.txt work.ms=0; } > $CAP/03-r3-c-auto-run-$i.txt 2>&1
  { echo "\$ ./kafka kafka-console-consumer --topic __consumer_offsets --from-beginning --formatter org.apache.kafka.tools.consumer.OffsetsMessageFormatter --timeout-ms 15000 2>/dev/null | sed 's/}}}{/}}}\n{/g' | grep '\"c-auto2-$i\"'"
    ./kafka kafka-console-consumer --topic __consumer_offsets --from-beginning --formatter org.apache.kafka.tools.consumer.OffsetsMessageFormatter --timeout-ms 15000 2>/dev/null | sed 's/}}}{/}}}\n{/g' | grep '"c-auto2-'$i'"'; } > $CAP/03-r3-c-auto-records-$i.txt 2>&1
  { echo "\$ python3 gaps.py $CAP/03-r3-c-auto-records-$i.txt"
    python3 gaps.py $CAP/03-r3-c-auto-records-$i.txt; } > $CAP/03-r3-c-auto-gaps-$i.txt 2>&1
done
