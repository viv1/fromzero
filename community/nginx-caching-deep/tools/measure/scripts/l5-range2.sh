#!/bin/sh
# l5-range2.sh CASE: like l5-range.sh, and prints the bytes received and all headers but Server/Date/Connection
q="http://localhost:18095/plain/r?case=$1&size=100000&ms=10"
echo "--- Range: bytes=0-99"; curl -s -D - -o /dev/null -w 'bytes received: %{size_download}\n' -H 'Range: bytes=0-99' "$q" | tr -d '\r' | grep -vE '^(Server|Date|Connection)|^$'
echo "--- no Range"; curl -s -D - -o /dev/null -w 'bytes received: %{size_download}\n' "$q" | tr -d '\r' | grep -vE '^(Server|Date|Connection)|^$'
echo "--- Range: bytes=0-99, now that it is cached"; curl -s -D - -o /dev/null -w 'bytes received: %{size_download}\n' -H 'Range: bytes=0-99' "$q" | tr -d '\r' | grep -vE '^(Server|Date|Connection)|^$'
