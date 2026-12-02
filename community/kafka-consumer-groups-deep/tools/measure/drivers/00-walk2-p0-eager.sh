. ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/walk-p0/drv.sh
for i in 1 2 3; do
  sleep $((RANDOM % 6))
  start w1 eager-w1-$i watchers w1; sleep 14
  if [ $i = 1 ]; then
   (cd $S; { echo '$ ./kafka kafka-consumer-groups --describe --group watchers --state'; ./kafka kafka-consumer-groups --describe --group watchers --state; echo '$ ./kafka kafka-topics --describe --topic __consumer_offsets | grep '"'"'Partition: 17\s'"'"; ./kafka kafka-topics --describe --topic __consumer_offsets | grep 'Partition: 17\s'; } > $CAP/00-walk2-p0-coordinator.txt 2>&1)
  fi
  start w2 eager-w2-$i watchers w2; sleep 10
  start w3 eager-w3-$i watchers w3; sleep 12
  stopm w1 w2 w3
done
