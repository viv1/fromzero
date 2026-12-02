. "$(dirname "$0")/l3-lib.sh"
U="$B/igncc/account?case=igncc&ms=10&h=Cache-Control:private"
r -b session=alice "$U"; r -b session=bob "$U"
