#!/bin/bash
. "$(dirname "$0")/common.sh"
# config cache (60s, proxy_pass http://cache-origin:9000), origin-raw. fresh nginx container.
st() { curl -s -D - -o /dev/null "$@" | tr -d '\r' | grep -E '^X-Cache' ; }
run "curl -s $U/a?x=1"
run "printf '%s' 'httpcache-origin:9000/a?x=1' | md5sum"
run "printf '%s' 'http://cache-origin:9000/a?x=1' | md5sum"
run "docker exec $N sh -c 'find /var/cache/nginx/api -type f'"
run "docker exec $N sh -c 'f=\$(find /var/cache/nginx/api -type f); head -c 900 \$f | strings'"
echo "--- argument order, case, Host header"
run "curl -s -D - -o /dev/null '$U/a?x=1&y=2' | grep X-Cache"
run "curl -s -D - -o /dev/null '$U/a?y=2&x=1' | grep X-Cache"
run "curl -s -D - -o /dev/null '$U/a?x=1&y=2' | grep X-Cache"
run "curl -s -D - -o /dev/null '$U/A?x=1' | grep X-Cache"
run "curl -s -D - -o /dev/null -H 'Host: other' '$U/a?x=1' | grep X-Cache"
echo "--- HEAD then GET of a fresh URL; origin log lines"
n=$(olines)
run "curl -s -I '$U/a?x=head'"
run "curl -s -D - -o /dev/null '$U/a?x=head' | grep X-Cache"
run "docker logs $O 2>&1 | tail -n +$((n+1))"
echo "--- POST then POST then GET"
n=$(olines)
run "curl -s -D - -o /dev/null -X POST '$U/a?x=post' | grep X-Cache"
run "curl -s -D - -o /dev/null -X POST '$U/a?x=post' | grep X-Cache"
run "curl -s -D - -o /dev/null '$U/a?x=post' | grep X-Cache"
run "docker logs $O 2>&1 | tail -n +$((n+1))"
echo "--- files on disk"
run "docker exec $N sh -c 'find /var/cache/nginx/api -type f | wc -l'"
