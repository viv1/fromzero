#!/bin/sh
# l5-nobuf.sh CASE: /nobuf/ (proxy_buffering off) twice; status each time, and the cache files that hold this URL. env: NGINX
q="http://localhost:18095/nobuf/p?case=$1&ms=10"
for i in 1 2; do echo "request $i: $(curl -s -D - -o /dev/null "$q" | tr -d '\r' | grep -E '^HTTP|^X-Cache-Status' | tr '\n' ' ')"; done
echo "files for this URL: $(docker exec $NGINX sh -c "find /var/cache/nginx/api -type f | xargs grep -a -l 'KEY: .*case=$1' 2>/dev/null | wc -l")"
