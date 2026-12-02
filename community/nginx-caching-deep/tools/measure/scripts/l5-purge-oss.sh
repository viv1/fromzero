#!/bin/sh
# l5-purge-oss.sh DIR: nginx -t on a config that uses proxy_cache_purge (config written into DIR)
cat > $1/purge.conf <<EOT
events {}
http { proxy_cache_path /tmp/zc keys_zone=z:1m; server { listen 80; location / { proxy_cache z; proxy_cache_purge PURGE from 127.0.0.1; proxy_pass http://127.0.0.1:1; } } }
EOT
docker run --rm -v $1/purge.conf:/etc/nginx/nginx.conf:ro nginx:1.30.8-alpine nginx -t 2>&1 | grep -v '^/docker-entrypoint\|^10-listen'
