#!/bin/sh
# l5-log.sh CASE: some requests to /micro/ (MISS, HIT, HIT, EXPIRED, HIT, a POST, then MISS and HIT on another URL), then the lines of cache.log, then the hit-ratio one-liner. env: NGINX
q="http://localhost:18095/micro/p?case=$1&ms=50"
curl -s -o /dev/null $q; curl -s -o /dev/null $q; curl -s -o /dev/null $q; sleep 2.1; curl -s -o /dev/null $q; curl -s -o /dev/null $q
curl -s -o /dev/null -X POST $q
curl -s -o /dev/null "http://localhost:18095/micro/q1?case=$1&ms=1"; curl -s -o /dev/null "http://localhost:18095/micro/q1?case=$1&ms=1"
docker exec $NGINX tail -8 /var/log/nginx/cache.log | head -8
echo "--- hit ratio"
docker exec $NGINX cat /var/log/nginx/cache.log | awk '{split($4,a,"="); c[a[2]]++; n++} END {for (k in c) printf "%-8s %d (%.0f%%)\n", (k==""?"-":k), c[k], 100*c[k]/n; print "total", n}'
