#!/bin/sh
# l5-small.sh CASE: 40 unique 100 KB URLs through /small/ (max_size=1m), one after another; then disk use every second for 20 s;
# then which n are still on disk. env: NGINX (nginx container name)
d=/var/cache/nginx/small
for n in $(seq 1 40); do curl -s -o /dev/null "http://localhost:18095/small/p?case=$1&n=$n&ms=1&size=100000"; done
echo "right after: files $(docker exec $NGINX find $d -type f | wc -l), $(docker exec $NGINX du -sk $d | cut -f1) KB"
for t in $(seq 1 20); do sleep 1; echo "t=$t s: files $(docker exec $NGINX find $d -type f | wc -l), $(docker exec $NGINX du -sk $d | cut -f1) KB"; done
echo "n still on disk:"
docker exec $NGINX sh -c "find $d -type f | xargs grep -a -h -o 'KEY: .*'" | sed -n 's/.*[?&]n=\([0-9]*\)&.*/\1/p' | sort -n | tr '\n' ' '; echo
