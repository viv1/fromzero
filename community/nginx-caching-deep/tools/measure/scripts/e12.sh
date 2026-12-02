#!/bin/bash
. "$(dirname "$0")/common.sh"
# config cache10m (proxy_cache_valid 200 10m, so the 65 s wait does not expire the entry). origin-raw.
x() { curl -s -D - -o /dev/null "$U/a?case=$1" | tr -d '\r' | grep X-Cache; }
for c in A B C D; do run "curl -s -D - -o /dev/null '$U/a?case=$c' | grep X-Cache"; done
run "docker exec $N find /var/cache/nginx/api -type f"
echo "=== restart the nginx container"
run "docker restart $N"; sleep 1
run "docker exec $N ps | grep -E 'nginx'"
run "curl -s -D - -o /dev/null '$U/a?case=A' | grep X-Cache"
echo "=== wait 65 s (the cache loader runs about 60 s after start)"; sleep 65
run "docker exec $N ps | grep -E 'nginx'"
run "curl -s -D - -o /dev/null '$U/a?case=B' | grep X-Cache"
echo "=== delete the file of C by hand"
f=$(docker exec $N sh -c "grep -l 'case=C' -r /var/cache/nginx/api")
run "docker exec $N rm $f"
run "curl -s -D - -o /dev/null '$U/a?case=C' | grep X-Cache"
run "curl -s -D - -o /dev/null '$U/a?case=C' | grep X-Cache"
echo "=== delete the file of D (requested twice just before, so its node is hot)"
run "curl -s -D - -o /dev/null '$U/a?case=D' | grep X-Cache"
f=$(docker exec $N sh -c "grep -l 'case=D' -r /var/cache/nginx/api")
run "docker exec $N rm $f"
run "curl -s -D - -o /dev/null '$U/a?case=D' | grep X-Cache"
run "curl -s -D - -o /dev/null '$U/a?case=D' | grep X-Cache"
echo "=== nginx log (stderr):"
run "docker logs $N 2>&1 | grep -v ' GET ' | tail -n 15"
