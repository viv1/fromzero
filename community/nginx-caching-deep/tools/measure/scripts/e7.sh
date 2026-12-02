#!/bin/bash
# precedence matrix. proxy_cache_valid 200 60s; origin = origin-raw (headers in the order given).
. "$(dirname "$0")/common.sh"
D2=$(date -u -d '+2 seconds' '+%a, %d %b %Y %H:%M:%S GMT')
PAST='Thu, 01 Jan 2026 00:00:00 GMT'
# one request: prints "status answer"
req() { # $1 = case id, rest = header values
  local id=$1; shift; local args=(--data-urlencode "case=$id" --data-urlencode ms=50)
  for h in "$@"; do args+=(--data-urlencode "h=$h"); done
  local out; out=$(curl -sG -D - "$U/a" "${args[@]}")
  echo "$(echo "$out" | tr -d '\r' | grep -i '^X-Cache-Status' | cut -d' ' -f2) answer=$(echo "$out" | grep -o '"answer": [0-9]*' | cut -d' ' -f2)"
}
try() { # $1 = case id, rest = header lines (origin sends them in this order)
  local id=$1; shift
  local d=""; for h in "$@"; do d="$d | $h"; done
  local a b c; a=$(req "$id" "$@"); b=$(req "$id" "$@"); sleep 3; c=$(req "$id" "$@")
  printf '%-6s headers:%s\n         t=0 %s   t=0 %s   t=3s %s\n' "$id" "${d:- (none)}" "$a" "$b" "$c"
}
echo "proxy_cache_valid 200 60s; origin sends the headers in the order shown; third request at 3 s"
try a
try b "Cache-Control:max-age=2"
try c1 "X-Accel-Expires:30" "Cache-Control:max-age=2"
try c2 "Cache-Control:max-age=2" "X-Accel-Expires:30"
try d1 "X-Accel-Expires:2" "Cache-Control:max-age=30"
try d2 "Cache-Control:max-age=30" "X-Accel-Expires:2"
D2=$(date -u -d '+2 seconds' '+%a, %d %b %Y %H:%M:%S GMT'); try e1 "Cache-Control:max-age=30" "Expires:$D2"
D2=$(date -u -d '+2 seconds' '+%a, %d %b %Y %H:%M:%S GMT'); try e2 "Expires:$D2" "Cache-Control:max-age=30"
D2=$(date -u -d '+2 seconds' '+%a, %d %b %Y %H:%M:%S GMT'); try f "Expires:$D2"
try g1 "Cache-Control:max-age=30, s-maxage=2"
try g2 "Cache-Control:s-maxage=2, max-age=30"
try h1 "Cache-Control:no-store"
try h2 "Cache-Control:private"
try h3 "Cache-Control:no-cache"
try h4 "Cache-Control:max-age=0"
try h5 "Cache-Control:no-store, private, no-cache, max-age=0"
try i1 "X-Accel-Expires:30" "Cache-Control:private"
try i2 "Cache-Control:private" "X-Accel-Expires:30"
try j "X-Accel-Expires:0"
try k1 "Set-Cookie:a=1"
try k2 "Set-Cookie:a=1" "Cache-Control:max-age=30"
try k3 "Cache-Control:max-age=30" "Set-Cookie:a=1"
try l "Vary:*"
try m "Expires:$PAST"
