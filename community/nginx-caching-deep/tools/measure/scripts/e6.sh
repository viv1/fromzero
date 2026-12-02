. "$(dirname "$0")/common.sh"
# config cache (60s)
run "curl -s -o /dev/null $U/products/92"
run "sleep 3; curl -si $U/products/92"
run "curl -si -H 'Cache-Control: no-cache' $U/products/92"
run "curl -si -H 'Pragma: no-cache' $U/products/92"
run "curl -si -H 'Cache-Control: max-age=0' $U/products/92"
