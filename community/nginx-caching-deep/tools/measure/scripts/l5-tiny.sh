#!/bin/sh
# l5-tiny.sh CASE: 2,000 different URLs through /tiny/ (keys_zone=tiny:32k, no max_size), then files, statuses of n=1 and n=2000, error log. env: NGINX
st() { curl -s -o /dev/null -D - "http://localhost:18095/tiny/p?case=$1&n=$2&ms=1" | tr -d '\r' | sed -n 's/^X-Cache-Status: //p'; }
bad=0; for n in $(seq 1 2000); do curl -s -o /dev/null -w '%{http_code}\n' "http://localhost:18095/tiny/p?case=$1&n=$n&ms=1"; done | sort | uniq -c
echo "files on disk: $(docker exec $NGINX find /var/cache/nginx/tiny -type f | wc -l)"
echo "ask n=1 again: $(st $1 1)"
echo "ask n=2000 again: $(st $1 2000)"
echo "error log lines: $(docker logs $NGINX 2>&1 | grep -c '\[error\]\|\[crit\]\|\[alert\]')"
docker logs $NGINX 2>&1 | grep '\[error\]\|\[crit\]\|\[alert\]' | head -3 | cut -c1-220
echo "distinct messages:"; docker logs $NGINX 2>&1 | grep '\[error\]\|\[crit\]\|\[alert\]' | sed 's/^[^ ]* [^ ]* //; s/, client.*//' | sort | uniq -c | head -5
