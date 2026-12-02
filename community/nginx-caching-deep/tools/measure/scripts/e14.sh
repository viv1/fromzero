#!/bin/bash
. "$(dirname "$0")/common.sh"
# config cache; ps right after a fresh start
run "docker run -d --name fzv-nginx-caching-deep-nginx --network fzv-nginx-caching-deep-net -p 18088:80 -v $PWD/conf/cache:/etc/nginx/conf.d:ro nginx:1.30.8-alpine >/dev/null; sleep 1; docker exec $N ps | grep -E 'master|cache'"
run "docker exec $N nginx -v 2>&1"
run "docker exec $N nginx -V 2>&1 | head -n 1"
run "docker exec $N nginx -T 2>&1 | head -n 3"
run "docker exec $N ls -ld /var/cache/nginx /var/cache/nginx/api"
run "docker exec $N ls -l /var/cache/nginx/api"
run "docker exec $N sh -c 'ps -o user,pid,args | grep \"nginx:\"'"
