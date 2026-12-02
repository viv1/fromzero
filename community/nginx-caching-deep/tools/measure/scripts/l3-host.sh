. "$(dirname "$0")/l3-lib.sh"
U="$B/host/account?case=host&ms=10"
r -H 'Host: a.example' "$U"; r -H 'Host: b.example' "$U"
U="$B/hostkey/account?case=hostkey&ms=10"
r -H 'Host: a.example' "$U"; r -H 'Host: b.example' "$U"
files case=host 3
