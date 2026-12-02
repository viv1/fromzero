. "$(dirname "$0")/l3-lib.sh"
U="$B/plain/account?case=private&ms=10&h=Cache-Control:private"
r -b session=alice "$U"; r -b session=bob "$U"; r "$U"; files case=private
