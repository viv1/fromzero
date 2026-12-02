#!/bin/sh
# l5-refresh.sh CASE: /refresh/ asked twice, then with X-Refresh: 1, then plain again; prints status line, X-Cache-Status and body each time
q="http://localhost:18095/refresh/p?case=$1&ms=1"
for h in "" "" "X-Refresh: 1" ""; do
  echo "--- request ${h:+with $h}"; curl -s -D - ${h:+-H "$h"} "$q" | tr -d '\r' | grep -E '^HTTP|^X-Cache-Status|^\{'
done
