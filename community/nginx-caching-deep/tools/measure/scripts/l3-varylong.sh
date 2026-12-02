. "$(dirname "$0")/l3-lib.sh"
long=$(for i in $(seq 1 17); do printf 'X-Made-Up-%02d,' $i; done | sed 's/,$//')
mid=$(for i in $(seq 1 8); do printf 'X-Made-Up-%02d,' $i; done | sed 's/,$//')
echo "# long Vary value: ${#long} characters; middle: ${#mid} characters"
U="$B/plain/account?case=varylong&ms=10&h=Vary:$long"
r "$U"; r "$U"
U="$B/plain/account?case=varymid&ms=10&h=Vary:$mid"
r "$U"; r "$U"
total
