. "$(dirname "$0")/l4-common.sh"
H1='h=Cache-Control:max-age=2%2C%20stale-while-revalidate=30'
H2='h=Cache-Control:max-age=2%2C%20stale-if-error=60'
echo "== stale-while-revalidate=30, no use_stale in /plain/"
cu "$U/plain/x?case=swr$ID&$H1"
sleep 3
ctl '?ms=2000'
echo '$ two curls at once'
for i in 1 2; do cu "$U/plain/x?case=swr$ID&$H1" & done; wait
ctl ''
sleep 1
echo "== stale-if-error=60, origin down"
cu "$U/plain/x?case=sie$ID&$H2"
sleep 3
kill_origin
cu "$U/plain/x?case=sie$ID&$H2"
revive_origin
