. ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/walk-p0/drv.sh
A=partition.assignment.strategy=org.apache.kafka.clients.consumer.CooperativeStickyAssignor
B=partition.assignment.strategy=org.apache.kafka.clients.consumer.RoundRobinAssignor
start c1 brk-c1 watchers-coop c1 $A; sleep 4; start c2 brk-c2 watchers-coop c2 $A; sleep 10
for i in 1 2 3; do
  sleep $((RANDOM % 6))
  start c9 brk-c9-$i watchers-coop c9 $B; wait $PID_c9
done
(cd $S; { echo '$ ./kafka kafka-consumer-groups --describe --group watchers-coop --state'; ./kafka kafka-consumer-groups --describe --group watchers-coop --state; } > $CAP/00-walk2-p0-brk-state.txt 2>&1
 { echo '$ ./lab check p0'; ./lab check p0; } > $CAP/00-walk2-p0-check-broken.txt 2>&1)
start c9 brk-c9-fixed watchers-coop c9 $B,org.apache.kafka.clients.consumer.CooperativeStickyAssignor; sleep 14
stopm c1 c2 c9
