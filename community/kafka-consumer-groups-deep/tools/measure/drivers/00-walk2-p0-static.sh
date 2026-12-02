. ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/walk-p0/drv.sh
for i in 1 2 3; do
  [ $i = 1 ] || sleep $((47 + RANDOM % 6))
  start s1 static-s1-$i watchers-static s1 group.instance.id=s1; sleep 8
  start s2 static-s2-$i-before watchers-static s2 group.instance.id=s2; sleep 8
  start s3 static-s3-$i watchers-static s3 group.instance.id=s3; sleep $((8 + RANDOM % 6))
  echo "$i kill $(date -u +%T.%N | cut -c1-12)"; docker kill $P-run-s2
  sleep 10
  start s2 static-s2-$i-after watchers-static s2 group.instance.id=s2; sleep 12
  stopm s1 s2 s3
done
