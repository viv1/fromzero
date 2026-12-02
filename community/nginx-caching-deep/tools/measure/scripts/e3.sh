. "$(dirname "$0")/common.sh"
# $1 = a|b (a: no cache, b: cache), $2 = fresh product id. Origin answers counted by docker logs lines.
LOAD=$HOME/fromzero/.fz/scratch/nginx-caching-deep/measure-1/load/load
[ "$1" = b ] && run "curl -s -o /dev/null $U/products/$2"   # priming request
echo "origin log lines before: $(olines)"
run "$LOAD $U/products/$2 1000 20"
echo "origin log lines after: $(olines)"
