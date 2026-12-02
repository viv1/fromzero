. ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/walk-p0/drv.sh
A=partition.assignment.strategy=org.apache.kafka.clients.consumer.CooperativeStickyAssignor
for i in 1 2 3; do
  sleep $((RANDOM % 6))
  start c1 coop-c1-$i watchers-coop c1 $A; sleep 8
  start c2 coop-c2-$i watchers-coop c2 $A; sleep 8
  start c3 coop-c3-$i watchers-coop c3 $A; sleep 11
  stopm c1 c2 c3
done
