#!/bin/sh
# l5-ownhdr.sh CASE: /ownhdr/ (has its own add_header) twice with curl -si; the response headers
for i in 1 2; do echo "--- request $i"; curl -si "http://localhost:18095/ownhdr/p?case=$1&ms=10" | tr -d '\r' | sed '/^$/q'; done
