#!/bin/bash
# the order of proxy_cache_valid lines (config l4-l5-extra): a 200, asked again after 4 s; then nginx's own gzip, no Vary from the API
U=http://localhost:18100
run() { printf "\$ %s\n" "$1"; bash -c "$1"; }
for l in anyfirst anylast; do
  echo "== /$l/"
  run "curl -si '$U/$l/x?ms=10' | grep X-Cache"; sleep 4
  run "curl -si '$U/$l/x?ms=10' | grep X-Cache"
done
echo '== /gz/: gzip on, the API sends no Vary'
for e in 'gzip' 'gzip, deflate, br' 'gzip, deflate' ''; do
  run "curl -si -H 'Accept-Encoding: $e' '$U/gz/x?ms=10&size=2000' | grep -a -i -E '^(X-Cache|Content-Encoding)'"
done
run "docker exec fzv-nginx-caching-deep-own3-n sh -c 'grep -la /gz/ \$(find /var/cache/nginx/api -type f) | wc -l'"
