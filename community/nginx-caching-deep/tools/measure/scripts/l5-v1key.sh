#!/bin/sh
# l5-v1key.sh CASE CONF: /v1key/ twice; then the key in CONF changes from "v1|" to "v2|", nginx reloads; ask again; list files. env: NGINX
q="http://localhost:18095/v1key/p?case=$1&ms=1"
st() { curl -s -D - -o /dev/null "$q" | tr -d '\r' | grep -E '^X-Cache-Status'; }
echo "before: $(st) / $(st)"
sed -i 's/"v1|\$host/"v2|$host/' $2; grep v1key $2 | grep -o 'proxy_cache_key "[^"]*"'
docker exec $NGINX nginx -s reload; sleep 1
echo "after reload: $(st) / $(st)"
echo "files with a key for this case:"
docker exec $NGINX sh -c "find /var/cache/nginx/api -type f | xargs grep -a -h -o 'KEY: .*case=$1.*'"
