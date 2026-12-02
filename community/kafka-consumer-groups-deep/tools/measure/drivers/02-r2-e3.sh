. ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/measure-8/lib.sh
H="partition.assignment.strategy=org.apache.kafka.clients.consumer.CooperativeStickyAssignor heartbeat.interval.ms=1000 auto.offset.reset=earliest"
for r in 1 2 3; do g=r2-ch-$r
 start Watcher $g w1 ${P}ch-$r-w1.txt $H
 start Watcher $g w2 ${P}ch-$r-w2.txt $H
 sleep 10; waitparts ${P}ch-$r-w2.txt; sleep 8
 sleep $((RANDOM % 2))
 start Watcher $g w3 ${P}ch-$r-w3.txt $H
 sleep 20; stopall w1 w2 w3; sleep 3
done
