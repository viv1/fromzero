. "$(dirname "$0")/common.sh"
# config cache (60s)
run "curl -s -o /dev/null -w '%{http_code}\n' $U/products/91"
echo "origin log lines before the 10 HITs: $(olines)"
run "for i in 1 2 3 4 5 6 7 8 9 10; do curl -s -o /dev/null -D - $U/products/91 | grep X-Cache-Status; done"
echo "origin log lines after: $(olines)"
