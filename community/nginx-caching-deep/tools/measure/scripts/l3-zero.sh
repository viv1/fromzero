. "$(dirname "$0")/l3-lib.sh"
U="$B/both/account?case=zero&ms=10"
r -b session=0 "$U"; r -b session=0 "$U"; r -b session= "$U"; r -b session= "$U"; r "$U"
