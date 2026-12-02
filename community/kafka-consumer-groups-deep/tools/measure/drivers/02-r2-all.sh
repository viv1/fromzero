S=~/fromzero/.fz/scratch/kafka-consumer-groups-deep/measure-8
for e in e1 e2 e3 e4 e5; do bash $S/$e.sh > $S/$e.out 2>&1; df -h / | tail -1 >> $S/df.txt; done
