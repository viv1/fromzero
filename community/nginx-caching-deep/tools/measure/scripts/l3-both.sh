. "$(dirname "$0")/l3-lib.sh"
U="$B/both/account?case=both&ms=10"
r "$U"; r "$U"; r -b session=alice "$U"; r -b session=alice "$U"; r -b session=bob "$U"; r -H 'Authorization: Bearer alice' "$U"; r "$U"
