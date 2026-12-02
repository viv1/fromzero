. "$(dirname "$0")/l3-lib.sh"
U="$B/plain/account?case=auth&ms=10"
r -H 'Authorization: Bearer alice' "$U"; r -H 'Authorization: Bearer bob' "$U"; r "$U"
U="$B/plain/account?case=authcc&ms=10&h=Cache-Control:max-age%3D30"
r -H 'Authorization: Bearer alice' "$U"; r -H 'Authorization: Bearer bob' "$U"; r "$U"
files case=auth 6
