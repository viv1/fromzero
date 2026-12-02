#!/bin/sh
# usage: origin.sh <dir-in-scratch>   (replaces our origin container, waits until it answers)
S=$HOME/fromzero/.fz/scratch/nginx-caching-deep/measure-1
docker rm -f fzv-nginx-caching-deep-origin >/dev/null 2>&1
docker run -d --name fzv-nginx-caching-deep-origin --network fzv-nginx-caching-deep-net --network-alias cache-origin -v $S/$1:/src -w /src -v fzv-nginx-caching-deep-gocache:/root/.cache/go-build golang:1.27.4-alpine go run . >/dev/null
for i in $(seq 150); do
  if docker exec fzv-nginx-caching-deep-origin wget -q -O /dev/null "http://localhost:9000/health?ms=0" 2>/dev/null; then echo up; exit 0; fi
  sleep 2
done
echo timeout
