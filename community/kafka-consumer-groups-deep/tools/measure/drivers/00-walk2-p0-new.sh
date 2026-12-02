. ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/walk-p0/drv.sh
for i in 1 2 3; do
  sleep $((RANDOM % 6))
  start n1 new-n1-$i watchers-new n1 group.protocol=consumer; sleep 8
  start n2 new-n2-$i watchers-new n2 group.protocol=consumer; sleep 9
  start n3 new-n3-$i watchers-new n3 group.protocol=consumer; sleep 12
  (cd $S; { echo '$ ./kafka kafka-consumer-groups --describe --group watchers-new --members --verbose'; ./kafka kafka-consumer-groups --describe --group watchers-new --members --verbose; } > $CAP/00-walk2-p0-new-members-$i.txt 2>&1)
  stopm n1 n2 n3
done
