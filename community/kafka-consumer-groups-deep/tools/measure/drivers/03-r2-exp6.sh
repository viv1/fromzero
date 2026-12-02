#!/bin/bash
cd ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/measure-5
export KCG_PREFIX=fzv-kafka-consumer-groups-deep-m5
until grep -q '^done' /tmp/claude-1001/-home-ubuntu-fromzero-test-fromzero/687cd6d8-6bb9-42c6-bd3c-eafd0d843d9f/tasks/bny307dqt.output; do sleep 3; done
CAP=~/fromzero/my-guides/kafka-consumer-groups-deep/captures/03-r2-
for kind in manual revoke auto; do for i in 1 2 3; do
  g=rb-$kind-$i
  case $kind in manual) mode=manual; extra="commit.every=1000";; revoke) mode=manual; extra="commit.every=1000 revoke.commit=true";; auto) mode=auto; extra="";; esac
  ./cap.sh $g-m1-run "NAME=$g-m1 timeout -s INT 48 ./run Committer.java $g m1 $mode $g-m1.txt work.ms=10 $extra" >/dev/null &
  sleep $((10 + RANDOM % 6))
  ./cap.sh $g-m2-run "NAME=$g-m2 timeout -s INT 25 ./run Committer.java $g m2 $mode $g-m2.txt work.ms=10 $extra" >/dev/null
  wait
  ./cap.sh $g-count "cat $g-m1.txt $g-m2.txt > $g-all.txt; python3 count.py $g-all.txt" >/dev/null
done; done
echo done
