#!/bin/sh
# l5-why.sh NAME QUERY: /plain/ asked twice with curl -si; headers only
for i in 1 2; do echo "--- request $i"; curl -si "http://localhost:18095/plain/w?case=$1&ms=10&$2" | tr -d '\r' | sed '/^$/q' | grep -vE '^(Server|Date|Connection):'; done
