. ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/measure-8/lib.sh
H="group.protocol=consumer auto.offset.reset=earliest"
for r in 1 2 3 4; do g=r2-pn-$r
 start Watcher $g w1 ${P}pn-$r-w1.txt $H
 start Watcher $g w2 ${P}pn-$r-w2.txt $H
 sleep 10; waitparts ${P}pn-$r-w2.txt; sleep 8
 sleep $((RANDOM % 6))
 start Watcher $g w3 ${P}pn-$r-w3.txt $H
 sleep 25; stopall w1 w2 w3; sleep 3
done
