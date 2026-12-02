#!/bin/bash
# usage: run.sh <variant: good|e2|e3|e5> <wait-seconds> <duration-seconds> [probe] [cut]
# probe: after each /account request also request /products/count-<unique> (shows the API's answer counter)
# cut: after the loop, delete the cache and send two requests 1 s apart (E4)
S=$HOME/fromzero/.fz/scratch/nginx-caching-deep/measure-1
P=fzv-nginx-caching-deep-m1; N=$P-ngx
V=$1; W=$2; DUR=$3; PROBE=$4; CUT=$5
URL=http://localhost:18289
load() { cp $S/$1.conf $S/nginx/api.conf; docker exec $N nginx -t 2>&1 | tail -1; docker exec $N nginx -s reload; sleep 1.5; }
echo "# load leak.conf"; date +%T; load leak
docker exec $N find /var/cache/nginx/shop -type f -delete
echo "# wait $W s, then alice"; sleep $W
date +%T; curl -si -b session=alice $URL/account; date +%T
echo "# load $V.conf"; if [ $V = e5 ]; then load good; else load $V; fi
if [ $V = e5 ]; then
  sleep 11.5
  docker exec $N nginx -T 2>/dev/null | grep -n 'proxy_cache\|^# configuration file /etc/nginx/conf.d'
  date +%T; echo "# X-Refresh anonymous"; curl -si -H 'X-Refresh: open-sesame' $URL/account; date +%T
  echo "# normal anonymous"; curl -si $URL/account; date +%T
  exit 0
fi
t0=$(date +%s.%N); k=0; u=0
while :; do
  tgt=$(awk "BEGIN{print $k*4}")
  now=$(awk -v a=$(date +%s.%N) -v b=$t0 'BEGIN{print a-b}')
  [ $(awk "BEGIN{print ($tgt>$DUR)}") = 1 ] && break
  d=$(awk "BEGIN{d=$tgt-$now; print (d>0?d:0)}"); sleep $d
  echo "## request $k at +$(awk -v a=$(date +%s.%N) -v b=$t0 'BEGIN{printf "%.1f",a-b}') s"; date +%T
  curl -si $URL/account; date +%T
  if [ -n "$PROBE" ]; then u=$((u+1)); echo "## probe count-$u"; curl -s $URL/products/count-$V-$u; fi
  k=$((k+1))
done
if [ -n "$CUT" ]; then
  echo "# delete cache"; docker exec $N find /var/cache/nginx/shop -type f -delete; date +%T
  for j in 1 2; do echo "## after delete $j"; date +%T; curl -si $URL/account; date +%T; sleep 1; done
fi
