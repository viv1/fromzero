#!/bin/bash
cd ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/measure-5
export KCG_PREFIX=fzv-kafka-consumer-groups-deep-m5
CAP=~/fromzero/my-guides/kafka-consumer-groups-deep/captures/03-r2-
FMT="./kafka kafka-console-consumer --topic __consumer_offsets --from-beginning --formatter org.apache.kafka.tools.consumer.OffsetsMessageFormatter --property print.timestamp=true --timeout-ms 15000 2>/dev/null | sed 's/}}}{/}}}\n{/g' | grep "
one() { # group mode waitexpr
  g=$1; m=$2; w=$3
  ca="NAME=$g-a ./run Committer.java $g m1 $m $g.txt work.ms=10 session.timeout.ms=10000"
  { echo "\$ $ca"; NAME=$g-a ./run Committer.java $g m1 $m $g.txt work.ms=10 session.timeout.ms=10000; } > ${CAP}${g}-a.txt 2>&1 &
  until grep -q assigned ${CAP}${g}-a.txt; do sleep 0.2; done
  sleep $(eval $w)
  ./cap.sh ${g}-kill "date +%T.%3N; docker kill fzv-kafka-consumer-groups-deep-m5-run-$g-a" >/dev/null
  wait
  sleep 12
  ./cap.sh ${g}-b "NAME=$g-b timeout -s INT 25 ./run Committer.java $g m1 $m $g.txt work.ms=10 session.timeout.ms=10000" >/dev/null
  ./cap.sh ${g}-count "python3 count.py $g.txt" >/dev/null
}
for mode in auto after before; do for i in 1 2 3; do
  one k-$mode-$i $mode 'echo $((5 + RANDOM % 10))'
done; done
for i in 1 2 3; do
  one k-early-$i auto 'echo $((1 + RANDOM % 3))'
  ./cap.sh k-early-$i-records "$FMT'\"k-early-$i\"'" >/dev/null
done
echo done
