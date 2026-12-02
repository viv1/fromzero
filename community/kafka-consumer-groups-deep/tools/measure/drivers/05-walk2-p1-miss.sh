cd ~/fromzero/.fz/scratch/kafka-consumer-groups-deep/walk-p1/ws
for p in before before2 before3; do
 f1=sink/$p-1.txt; f2=sink/$p-2.txt
 echo "== $p: $(cat $f1 $f2 | wc -l) lines, $(cat $f1 $f2 | cut -d' ' -f1 | sort -u | wc -l) distinct"
 awk '{last[$2] = $3} END {for (q in last) print "  first run got to:", q, last[q] + 1}' $f1 | sort -n -k5
 for q in 0 1 2 3 4 5; do n=$(awk -v q=$q '$2==q{print $3}' $f1 $f2 | sort -un | wc -l); [ $n != 2000 ] && echo "  partition $q: $n of 2000 offsets seen, missing $((2000-n))"; done
done
