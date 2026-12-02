#!/bin/bash
cd ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/measure-5
export KCG_PREFIX=fzv-kafka-consumer-groups-deep-m5
FMT="./kafka kafka-console-consumer --topic __consumer_offsets --from-beginning --formatter org.apache.kafka.tools.consumer.OffsetsMessageFormatter --property print.timestamp=true --timeout-ms 15000 2>/dev/null | sed 's/}}}{/}}}\n{/g' | grep "
for i in 1 2 3; do
  sleep $((RANDOM % 6))
  ./cap.sh c-auto-run-$i "NAME=c-auto-$i timeout -s INT 22 ./run Committer.java c-auto-$i m1 auto c-auto-$i.txt work.ms=0"
  ./cap.sh c-auto-records-$i "$FMT'\"c-auto-$i\"'"
  ./cap.sh c-auto-gaps-$i "python3 gaps.py ~/fromzero/my-guides/kafka-consumer-groups-deep/captures/03-r2-c-auto-records-$i.txt"
done
for i in 1 2 3; do
  sleep $((RANDOM % 6))
  ./cap.sh c-autoslow-run-$i "NAME=c-autoslow-$i timeout -s INT 70 ./run Committer.java c-autoslow-$i m1 auto c-autoslow-$i.txt work.ms=40 auto.offset.reset=earliest"
  ./cap.sh c-autoslow-records-$i "$FMT'\"c-autoslow-$i\"'"
  ./cap.sh c-autoslow-gaps-$i "python3 gaps.py ~/fromzero/my-guides/kafka-consumer-groups-deep/captures/03-r2-c-autoslow-records-$i.txt"
done
echo done
