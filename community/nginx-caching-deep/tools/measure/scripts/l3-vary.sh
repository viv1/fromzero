. "$(dirname "$0")/l3-lib.sh"
U="$B/plain/account?case=vary&ms=10&h=Vary:Accept-Language"
for l in en de en de 'en-US,en;q=0.9'; do r -H "Accept-Language: $l" "$U"; done
r "$U"; r -H 'Accept-Language: en' "$U"
files case=vary 5
