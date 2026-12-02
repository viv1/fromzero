#!/bin/sh
# l5-setup.sh SCRATCH: how the measurements for lesson 5 were set up (names fzv-nginx-caching-deep-m5-*)
S=$1; P=fzv-nginx-caching-deep-m5
docker network create $P-net; docker volume create $P-gocache
docker run -d --name $P-origin --network $P-net --network-alias cache-origin -v $P-gocache:/root/.cache/go-build -v $S/origin-full:/src:ro -w /src golang:1.27.4-alpine go run .
docker run --rm -v $S/rate:/src:ro -v $S:/out -v $P-gocache:/root/.cache/go-build -w /src -e CGO_ENABLED=0 -e GOCACHE=/root/.cache/go-build golang:1.27.4-alpine go build -o /out/ratebin .
docker run -d --name $P-nginx --network $P-net -v $S/conf:/etc/nginx/conf.d:ro -p 127.0.0.1:18095:80 nginx:1.30.8-alpine
# between experiments: docker rm -f the nginx container and run the last command again (empty cache)
