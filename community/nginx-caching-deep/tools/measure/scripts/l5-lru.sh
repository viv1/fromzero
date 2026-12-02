#!/bin/sh
# l5-lru.sh CASE: 40 unique 100 KB URLs through /small/ (max_size=1m); after every 5 new ones, ask n=1..5 again (prints their statuses).
# After 8 s, lists the n still on disk. env: NGINX
d=/var/cache/nginx/small
get() { curl -s -o /dev/null -D - "http://localhost:18095/small/p?case=$1&n=$2&ms=1&size=100000" | tr -d '\r' | sed -n 's/^X-Cache-Status: //p'; }
for n in $(seq 1 40); do
  get $1 $n >/dev/null
  if [ $((n % 5)) = 0 ]; then echo "after n=$n, re-ask 1..5: $(for k in 1 2 3 4 5; do get $1 $k; done | tr '\n' ' ')"; fi
done
sleep 8
echo "n still on disk:"
docker exec $NGINX sh -c "find $d -type f | xargs grep -a -h -o 'KEY: .*'" | sed -n 's/.*[?&]n=\([0-9]*\)&.*/\1/p' | sort -n | tr '\n' ' '; echo
