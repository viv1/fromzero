#!/bin/bash
# nginx -t and reload while the origin container is stopped (its name is gone from Docker's DNS)
run() { printf "\$ %s\n" "$1"; sh -c "$1" 2>&1; }
run 'docker stop -t 1 fzv-nginx-caching-deep-own-o >/dev/null'
run 'docker exec fzv-nginx-caching-deep-own-n nginx -t'
run 'docker exec fzv-nginx-caching-deep-own-n nginx -s reload'
sleep 2
run 'docker logs --tail 3 fzv-nginx-caching-deep-own-n'
