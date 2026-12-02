. "$(dirname "$0")/common.sh"
# no cache; $1 = URL id so each run is a fresh product
for i in 1 2 3 4 5; do run "curl -s -o /dev/null -w '%{http_code} %{time_total}\n' $U/products/$1"; done
for i in 1 2 3; do run "curl -s $U/products/$1"; done
run "curl -si $U/products/$1"
