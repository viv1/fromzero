#!/bin/bash
# cap.sh <capture-name> <command string>: saves "$ cmd" + output to captures/03-r2-<name>.txt
export KCG_PREFIX=fzv-kafka-consumer-groups-deep-m5
cd ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/measure-5
f=~/fromzero/my-guides/kafka-consumer-groups-deep/captures/03-r2-$1.txt
{ echo "\$ $2"; bash -c "$2"; } > "$f" 2>&1
echo "exit $? -> $f"
