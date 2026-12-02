#!/bin/bash
. "$(dirname "$0")/common.sh"
# config e9, origin-raw: for each location, a 200 and a 404 (code=404), each asked twice; then files on disk
st() { curl -s -o /dev/null -w '%{http_code}' -D - "$1" | tr -d '\r' | awk '/^HTTP/{c=$2} /^X-Cache-Status/{s=$2} END{print c, s}'; }
for loc in novalid v200 any nocode; do
  for code in 200 404; do
    u="$U/$loc/a?case=e9-$loc&code=$code"
    echo "$loc code=$code: 1st: $(st $u)   2nd: $(st $u)"
  done
done
echo "files in /var/cache/nginx/api:"; docker exec $N sh -c 'find /var/cache/nginx/api -type f | wc -l'
