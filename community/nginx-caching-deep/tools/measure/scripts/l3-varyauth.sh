. "$(dirname "$0")/l3-lib.sh"
U="$B/plain/account?case=varyauth&ms=10&h=Vary:Authorization"
r -H 'Authorization: Bearer alice' "$U"; r -H 'Authorization: Bearer bob' "$U"; r -H 'Authorization: Bearer alice' "$U"
files case=varyauth 5
