#!/bin/sh
# l5-query.sh CASE: the query string in the key. Prints status and answer number of each request.
g() { echo "$1 -> $(curl -s -D - "http://localhost:18095$1" | tr -d '\r' | grep -E '^X-Cache-Status|^\{' | sed 's/, "made_at.*//; s/{.*"answer"/answer/' | tr '\n' ' ')"; }
c=$1
echo "== /plain/ (key has the whole URI)"
g "/plain/p?case=$c&id=1&utm_source=a&ms=10"; g "/plain/p?case=$c&id=1&utm_source=b&ms=10"; g "/plain/p?case=$c&id=1&ms=10"
echo "== /argkey/ (key has only arg_page)"
g "/argkey/p?case=$c&page=1&utm_source=a&ms=10"; g "/argkey/p?case=$c&page=1&utm_source=b&ms=10"
g "/argkey/p?case=$c&page=1&sort=price&ms=10"; g "/argkey/p?case=$c&page=1&sort=name&ms=10"
