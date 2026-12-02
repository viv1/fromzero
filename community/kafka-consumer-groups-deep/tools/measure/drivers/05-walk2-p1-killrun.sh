#!/bin/bash
# killrun.sh <commit> <group> <name> <file-prefix> <capture-tag>: the page's three steps of task 2 / 4
S=~/fromzero/.fz/scratch/kafka-consumer-groups-deep/walk-p1
CAP=~/fromzero/my-guides/kafka-consumer-groups-deep/captures
P=fzv-kafka-consumer-groups-deep-walk1
commit=$1 group=$2 name=$3 fp=$4 tag=$5
extra="commit=$commit session.timeout.ms=10000"; [ "$commit" = after ] && extra="commit=after session.timeout.ms=10000"
cd $S/ws || exit 1
sleep $((RANDOM % 6))
c1=$CAP/05-walk2-p1-$tag-run1.txt; c2=$CAP/05-walk2-p1-$tag-run2.txt
cmd1="NAME=$name ./run sink/OrderSink.java $group $name sink/$fp-1.txt $extra"
cmd2="NAME=$name ./run sink/OrderSink.java $group $name sink/$fp-2.txt $extra"
{ echo "\$ $cmd1"; NAME=$name ./run sink/OrderSink.java $group $name sink/$fp-1.txt $extra </dev/null; } > $c1 2>&1 &
end=$((SECONDS+150))
while [ $SECONDS -lt $end ]; do grep -qE 'total (4[0-9]{3}|[5-9][0-9]{3})' $c1 && break; sleep 0.3; done
{ echo "\$ docker kill $P-run-$name"; docker kill $P-run-$name; } > $CAP/05-walk2-p1-$tag-kill.txt 2>&1
wait
{ echo "\$ $cmd2"; NAME=$name ./run sink/OrderSink.java $group $name sink/$fp-2.txt $extra </dev/null; } > $c2 2>&1 &
end=$((SECONDS+240))
while [ $SECONDS -lt $end ]; do grep -qE 'processed 0 \(total [1-9]' $c2 && break; sleep 0.5; done
docker kill -s INT $P-run-$name >/dev/null 2>&1
wait
{ echo "\$ cat sink/$fp-*.txt | wc -l"; cat sink/$fp-*.txt | wc -l; echo "\$ cut -d' ' -f1 sink/$fp-*.txt | sort -u | wc -l"; cut -d' ' -f1 sink/$fp-*.txt | sort -u | wc -l; } > $CAP/05-walk2-p1-$tag-count.txt
tail -4 $c1; echo ---; grep -E 'assigned|stopped|leaving' $c2; tail -2 $c2; cat $CAP/05-walk2-p1-$tag-count.txt; ls sink
