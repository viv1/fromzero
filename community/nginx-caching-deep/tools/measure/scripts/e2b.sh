. "$(dirname "$0")/common.sh"
# MISS timing line first, then 5 more, to match the lesson text: first request (MISS) then 5 (HIT)
run "curl -s -o /dev/null -w '%{http_code} %{time_total}\n' $U/products/$1"
for i in 1 2 3 4 5; do run "curl -s -o /dev/null -w '%{http_code} %{time_total}\n' $U/products/$1"; done
