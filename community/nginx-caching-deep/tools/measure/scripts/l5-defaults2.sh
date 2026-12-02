#!/bin/sh
# l5-defaults2.sh CASE: like l5-defaults.sh, but docker stats shows 0B here (no memory cgroup), so it adds the VmRSS and RssShmem
# of every nginx process (from /proc) before and after 1,000 distinct cached URLs in the 10m zone (api). env: NGINX
rss() { docker exec $NGINX sh -c 'for p in /proc/[0-9]*; do n=$(cat $p/comm); [ "$n" = nginx ] && echo "$n pid ${p#/proc/}: $(grep -E "^(VmRSS|RssShmem)" $p/status | tr -s " \n" " ")"; done'; }
docker exec $NGINX nginx -V 2>&1 | head -1
docker stats --no-stream --format 'docker stats: {{.Name}} mem {{.MemUsage}}' $NGINX
echo "before:"; rss
for n in $(seq 1 1000); do curl -s -o /dev/null "http://localhost:18095/plain/k?case=$1&n=$n&ms=1"; done
echo "files: $(docker exec $NGINX find /var/cache/nginx/api -type f | wc -l)"
echo "after 1,000 keys:"; rss
