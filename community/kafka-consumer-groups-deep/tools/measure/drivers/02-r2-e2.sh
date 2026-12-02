. ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/measure-8/lib.sh
CS=partition.assignment.strategy=org.apache.kafka.clients.consumer.CooperativeStickyAssignor
for r in 1 2 3; do g=r2-sc-$r
 start Watcher $g w1 ${P}sc-$r-w1.txt auto.offset.reset=earliest $CS
 start Slow $g s2 ${P}sc-$r-s2.txt auto.offset.reset=earliest $CS
 sleep 12; waitparts ${P}sc-$r-s2.txt; sleep 5
 sleep $((RANDOM % 3))
 start Watcher $g w3 ${P}sc-$r-w3.txt auto.offset.reset=earliest $CS
 sleep 25; stopall w1 s2 w3; sleep 3
done
