#!/bin/bash
# usage: cfg.sh A|B
S=$HOME/fromzero/.fz/scratch/nginx-caching-deep/measure-2; N=fzv-nginx-caching-deep-m2
if [ $1 = B ]; then sed 's/proxy_cache_lock on;/proxy_cache_lock on;\n    proxy_cache_lock_timeout 1s;/' $S/good.orig > $S/nginx/api.conf; else cp $S/good.orig $S/nginx/api.conf; fi
docker exec $N-ngx nginx -t && docker exec $N-ngx nginx -s reload; sleep 1.5
