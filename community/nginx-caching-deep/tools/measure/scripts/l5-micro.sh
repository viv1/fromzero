#!/bin/sh
# l5-micro.sh LOCATION CASE: 1,000 requests over 10 s (100/s), origin work 500 ms; then count the origin's answers for this case
# env: RATE (path of the static rate binary), ORIGIN (origin container name)
echo "== $1 case=$2"
$RATE "http://localhost:18095/$1/x?case=$2&ms=500" 100 10
echo "origin answers: $(docker logs $ORIGIN 2>&1 | grep -c "case=$2&")"
