#!/bin/bash
. "$(dirname "$0")/common.sh"
# config e11 + origin-raw. Each location has its own case= so keys do not collide.
st() { curl -s -D - -o /dev/null "$@" | tr -d '\r' | grep -E '^X-Cache' ; }
echo "=== MISS, HIT"; run "curl -s -D - -o /dev/null '$U/plain/a?case=p' | grep X-Cache"; run "curl -s -D - -o /dev/null '$U/plain/a?case=p' | grep X-Cache"
echo "=== EXPIRED (valid 2s, wait 3s)"
run "curl -s -D - -o /dev/null '$U/expire/a?case=e' | grep X-Cache"; sleep 3
run "curl -s -D - -o /dev/null '$U/expire/a?case=e' | grep X-Cache"
echo "=== BYPASS (proxy_cache_bypass \$arg_fresh)"
run "curl -s -D - -o /dev/null '$U/bypass/a?case=b' | grep X-Cache"
run "curl -s -D - -o /dev/null '$U/bypass/a?case=b' | grep X-Cache"
run "curl -s -D - -o /dev/null '$U/bypass/a?case=b&fresh=1' | grep X-Cache"
echo "=== REVALIDATED (valid 2s, proxy_cache_revalidate on, etag=abc)"
run "curl -s -D - -o /dev/null '$U/reval/a?case=r&etag=abc' | grep X-Cache"; sleep 3
n=$(olines)
run "curl -s -D - -o /dev/null '$U/reval/a?case=r&etag=abc' | grep X-Cache"
run "docker logs $O 2>&1 | tail -n +$((n+1))"
echo "=== UPDATING (valid 2s, use_stale updating, origin takes 2000 ms)"
run "curl -s -D - -o /dev/null '$U/updating/a?case=u&ms=2000' | grep X-Cache"; sleep 3
run "curl -s -D - -o /dev/null '$U/updating/a?case=u&ms=2000' | grep X-Cache &"
sleep 0.5
run "curl -s -D - -o /dev/null '$U/updating/a?case=u&ms=2000' | grep X-Cache"
wait; sleep 2
echo "=== empty: location without proxy_cache, access log with \$upstream_cache_status"
run "curl -s -D - -o /dev/null '$U/nocache/a?case=n' | grep -c X-Cache"
run "docker exec $N grep nocache /var/log/nginx/cs.log"
run "docker exec $N tail -n 5 /var/log/nginx/cs.log"
echo "=== STALE (valid 2s, use_stale error; origin stopped after expiry)"
run "curl -s -D - -o /dev/null '$U/stale/a?case=s' | grep X-Cache"; sleep 3
run "docker stop $O"
run "curl -s -D - -o /dev/null -w 'total %{time_total}\n' '$U/stale/a?case=s' | grep -E 'X-Cache|total'"
run "curl -s -o /dev/null -w '%{http_code}\n' '$U/plain/a?case=never-cached'"
run "docker start $O"
