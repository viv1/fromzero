. "$(dirname "$0")/l3-lib.sh"
U="$B/plain/account?case=varycookie&ms=10&h=Vary:Cookie"
r -b session=alice "$U"; r -b session=bob "$U"; r -b session=alice "$U"; r "$U"; r -b 'session=alice; theme=dark' "$U"
files case=varycookie 5
