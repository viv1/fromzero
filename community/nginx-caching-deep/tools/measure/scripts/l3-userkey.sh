. "$(dirname "$0")/l3-lib.sh"
U="$B/userkey/account?case=userkey&ms=10"
r -b session=alice "$U"; r -b session=bob "$U"; r -b session=alice "$U"; r "$U"
files case=userkey 4
