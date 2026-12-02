#!/bin/sh
# usage: nginx.sh <conf-dir-in-scratch>  (recreates nginx container with that dir as conf.d)
S=$HOME/fromzero/.fz/scratch/nginx-caching-deep/measure-1
docker rm -f fzv-nginx-caching-deep-nginx >/dev/null 2>&1
docker run -d --name fzv-nginx-caching-deep-nginx --network fzv-nginx-caching-deep-net -p 18088:80 -v $S/conf/$1:/etc/nginx/conf.d:ro nginx:1.30.8-alpine >/dev/null
sleep 2
