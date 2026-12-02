. ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/measure-8/lib.sh
for r in 1 2 3; do g=r2-st-$r
 for n in w1 w2 w3; do start Watcher $g $n ${P}st-$r-$n.txt group.instance.id=$n session.timeout.ms=30000 auto.offset.reset=earliest; done
 sleep 10; waitparts ${P}st-$r-w3.txt; sleep 8
 sleep $((RANDOM % 4))
 { echo '$ date +%T.%3N; docker stop -t 10 fzv-kafka-consumer-groups-deep-m8-run-w3'; date +%T.%3N; docker stop -t 10 fzv-kafka-consumer-groups-deep-m8-run-w3; } > $CAP/${P}st-$r-stop.txt 2>&1
 sleep 40; stopall w1 w2; sleep 3
done
