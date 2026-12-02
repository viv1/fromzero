. "$(dirname "$0")/l3-lib.sh"
U="$B/bypass/account?case=bypassonly&ms=10"
r "$U"; r "$U"; r -b session=alice "$U"; r "$U"
