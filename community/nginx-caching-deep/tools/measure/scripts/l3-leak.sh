. "$(dirname "$0")/l3-lib.sh"
U="$B/plain/account?case=leak&ms=10"
r -b session=alice "$U"; r -b session=bob "$U"; r "$U"; total
