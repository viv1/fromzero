. "$(dirname "$0")/l3-lib.sh"
U="$B/ignvary/account?case=ignvary&ms=10&h=Vary:Accept-Language"
r -H 'Accept-Language: en' "$U"; r -H 'Accept-Language: de' "$U"
