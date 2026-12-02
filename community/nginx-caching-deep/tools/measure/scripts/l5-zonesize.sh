#!/bin/sh
# l5-zonesize.sh SIZE DIR: nginx -t on a config whose cache zone is SIZE (config written into DIR)
cat > $2/z$1.conf <<EOT
events {}
http { proxy_cache_path /tmp/zc keys_zone=z:$1; server { listen 80; location / { proxy_cache z; proxy_pass http://127.0.0.1:1; } } }
EOT
docker run --rm -v $2/z$1.conf:/etc/nginx/nginx.conf:ro nginx:1.30.8-alpine nginx -t
