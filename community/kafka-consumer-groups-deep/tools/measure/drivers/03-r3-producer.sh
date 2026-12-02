#!/bin/sh
# producer at 100/s, run from the scratch folder
export KCG_PREFIX=fzv-kafka-consumer-groups-deep-m12
exec ./kafka kafka-producer-perf-test --topic orders --num-records 36000 --throughput 100 --record-size 100 --command-property partitioner.class=org.apache.kafka.clients.producer.RoundRobinPartitioner
