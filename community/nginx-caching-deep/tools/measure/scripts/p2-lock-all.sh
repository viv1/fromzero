#!/bin/bash
S=$HOME/fromzero/.fz/scratch/nginx-caching-deep/measure-2; C=$HOME/fromzero/my-guides/nginx-caching-deep/captures; N=fzv-nginx-caching-deep-m2
P=83-p2-lock; W=(0 1.3 2.7)
waith(){ for i in $(seq 60); do docker exec $N-api wget -qO- http://localhost:9000/health >/dev/null 2>&1 && return; sleep 1; done; }
for v in A B; do $S/cfg.sh $v >/dev/null 2>&1
 for r in 1 2 3; do sleep ${W[$((r-1))]}
  $S/rec.sh $C/$P-hang-$v-$r.txt "docker exec $N-api touch /tmp/slow; seq 10 | xargs -P 10 -I{} curl -s -o /dev/null -w '%{http_code} %{time_total}\\n' http://localhost:18489/products/hang-$v-$r; docker exec $N-api rm -f /tmp/slow"
  sleep 2
 done; done
$S/cfg.sh B >/dev/null 2>&1
for r in 1 2 3; do sleep ${W[$((r-1))]}
 $S/rec.sh $C/$P-normal-B-$r.txt "seq 50 | xargs -P 50 -I{} curl -s http://localhost:18489/products/normal-B-$r | sort | uniq -c"
done
for v in B A; do $S/cfg.sh $v >/dev/null 2>&1
 for r in 1 2 3; do sleep ${W[$((r-1))]}
  $S/rec.sh $C/$P-down-$v-$r.txt "docker stop -t 1 $N-api; seq 10 | xargs -P 10 -I{} curl -s -o /dev/null -w '%{http_code} %{time_total}\\n' http://localhost:18489/products/down-$v-$r; docker start $N-api"
  waith
 done; done
