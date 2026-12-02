. ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/walk-p0/drv.sh
A=partition.assignment.strategy=org.apache.kafka.clients.consumer.CooperativeStickyAssignor
r() { sleep $((6 + RANDOM % 6)).$((RANDOM % 10)); }
for i in 4 5 6; do
  start n1 new-n1-$i watchers-new n1 group.protocol=consumer; r; start n2 new-n2-$i watchers-new n2 group.protocol=consumer; r
  start n3 new-n3-$i watchers-new n3 group.protocol=consumer; sleep 16
  stopm n1 n2 n3
  start c1 coop-c1-$i watchers-coop c1 $A; r; start c2 coop-c2-$i watchers-coop c2 $A; r
  start c3 coop-c3-$i watchers-coop c3 $A; sleep 11
  stopm c1 c2 c3
done
