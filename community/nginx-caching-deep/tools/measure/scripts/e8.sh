. "$(dirname "$0")/common.sh"
# config cache (60s), origin-raw
run "curl -si -G $U/a --data-urlencode case=hdr --data-urlencode 'h=X-Accel-Expires:30' --data-urlencode 'h=Cache-Control:max-age=2' --data-urlencode 'h=Expires:Thu, 01 Jan 2030 00:00:00 GMT'"
echo "--- origin directly, to see what it sent:"
run "docker exec $N sh -c \"wget -S -q -O /dev/null 'http://cache-origin:9000/a?case=hdr2&ms=0&h=X-Accel-Expires%3A30&h=Cache-Control%3Amax-age%3D2' 2>&1 | grep -iE 'X-Accel|Cache-Control'\""
run "docker exec $N sh -c \"wget -S -q -O /dev/null 'http://cache-origin:9000/a?case=hdr3&ms=0&h=Cache-Control%3Amax-age%3D2&h=X-Accel-Expires%3A30' 2>&1 | grep -iE 'X-Accel|Cache-Control'\""
