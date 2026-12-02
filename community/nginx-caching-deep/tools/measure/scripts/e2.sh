. "$(dirname "$0")/common.sh"
# with cache; $1 = fresh product id
run "curl -si $U/products/$1"
for i in 1 2 3 4 5; do run "curl -s -o /dev/null -w '%{http_code} %{time_total}\n' $U/products/$1"; done
run "curl -si $U/products/$1"
