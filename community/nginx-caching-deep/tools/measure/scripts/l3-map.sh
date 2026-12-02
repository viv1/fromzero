#!/bin/bash
# 1. map: session=0 twice, then no cookie.  2. a location with its own bypass/no_cache: does the server's still apply?
U=http://localhost:18096
run() { printf "\$ %s\n" "$1"; sh -c "$1"; }
g() { run "curl -s -i $2 '$U$1' | grep -E 'X-Cache|user'"; }
g '/map/a?case=m&ms=10' '-b session=0'
g '/map/a?case=m&ms=10' '-b session=0'
g '/map/a?case=m&ms=10' ''
g '/map/a?case=m&ms=10' ''
g '/map/a?case=m&ms=10' "-H 'Authorization: Bearer alice'"
echo '=== a location with its own directives'
g '/own/a?case=o&ms=10' '-b session=alice'
g '/own/a?case=o&ms=10' ''
