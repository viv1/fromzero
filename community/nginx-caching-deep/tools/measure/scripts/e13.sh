#!/bin/bash
. "$(dirname "$0")/common.sh"
# config inactive3 (inactive=3s, proxy_cache_valid 200 60s). $1 = idle|control
files() { docker exec $N sh -c 'find /var/cache/nginx/api -type f | wc -l'; }
run "curl -s -D - -o /dev/null '$U/a?case=$1' | grep X-Cache"
echo "files on disk: $(files)"
for s in $(seq 1 15); do
  sleep 1
  [ "$1" = control ] && curl -s -o /dev/null "$U/a?case=$1"
  echo "t=${s}s files on disk: $(files)"
done
run "curl -s -D - -o /dev/null '$U/a?case=$1' | grep X-Cache"
