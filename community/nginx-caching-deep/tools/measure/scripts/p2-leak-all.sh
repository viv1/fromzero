#!/bin/bash
S=$HOME/fromzero/.fz/scratch/nginx-caching-deep/measure-1; C=$HOME/fromzero/my-guides/nginx-caching-deep/captures
W=(0 1.3 2.7)
for i in 1 2 3; do w=${W[$((i-1))]}
 for spec in "e1 good 60 probe" "e2 e2 30" "e3 e3 30" "e4 good 20 probe cut"; do
  set -- $spec; name=$1; shift; cmd="$S/run.sh $* "; cmd="$S/run.sh $1 $w $2 $3 $4"; cmd=${cmd% }
  { echo "\$ $cmd"; $S/run.sh $1 $w $2 $3 $4; } > $C/80-p2-$name-$i.txt 2>&1
 done
done
cmd="$S/run.sh e5 0 0"
{ echo "\$ $cmd"; $S/run.sh e5 0 0; } > $C/80-p2-e5-1.txt 2>&1
echo done > $S/all.done
