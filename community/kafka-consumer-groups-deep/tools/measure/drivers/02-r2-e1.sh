. ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/measure-8/lib.sh
for i in 1 2 3 4; do g=r2-se-$i
 start Watcher $g w1 ${P}se-$i-w1.txt auto.offset.reset=earliest
 start Slow $g s2 ${P}se-$i-s2.txt auto.offset.reset=earliest
 sleep 12; waitparts ${P}se-$i-s2.txt; sleep 5
 sleep $((RANDOM % 6))
 start Watcher $g w3 ${P}se-$i-w3.txt auto.offset.reset=earliest
 sleep 20; stopall w1 s2 w3; sleep 3
done
