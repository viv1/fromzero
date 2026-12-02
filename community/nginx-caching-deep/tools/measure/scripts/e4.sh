. "$(dirname "$0")/common.sh"
# config cache5 (proxy_cache_valid 200 5s)
run "curl -si $U/products/82"
run "curl -si $U/products/82"
sleep 6; echo "(sleep 6)"
run "curl -si $U/products/82"
run "curl -si $U/products/82"
