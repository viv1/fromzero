#!/bin/bash
cd "$(dirname "$0")"
C=~/fromzero/my-guides/kafka-consumer-groups-deep/captures
for i in 1 2 3; do { echo "\$ ./state.sh st-$i"; ./state.sh st-$i; } > $C/04-r2a-state-classic-$i.txt 2>&1; df -h / | tail -1 > df-$i.txt; done
for i in 1 2 3; do { echo "\$ ./state.sh st-new-$i group.protocol=consumer"; ./state.sh st-new-$i group.protocol=consumer; } > $C/04-r2a-state-consumer-$i.txt 2>&1; df -h / | tail -1 > df-n$i.txt; done
echo done > loop.done
