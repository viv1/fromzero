#!/bin/sh
# l5-encoding.sh LOCATION CASE: the origin answers Vary: Accept-Encoding; ask with four Accept-Encoding values, then again; count cache files. env: NGINX
q="http://localhost:18095/$1/p?case=$2&h=Vary:Accept-Encoding&ms=10"
for round in first again; do
  for ae in "gzip" "gzip, deflate, br" "gzip, deflate" none; do
    if [ "$ae" = none ]; then s=$(curl -s -D - -o /dev/null -H 'Accept-Encoding:' "$q"); else s=$(curl -s -D - -o /dev/null -H "Accept-Encoding: $ae" "$q"); fi
    echo "$round, Accept-Encoding: $ae -> $(echo "$s" | tr -d '\r' | grep -E '^HTTP|^X-Cache-Status' | tr '\n' ' ')"
  done
done
echo "files for this URL: $(docker exec $NGINX sh -c "find /var/cache/nginx/api -type f | xargs grep -a -l 'KEY: .*case=$2' 2>/dev/null | wc -l")"
