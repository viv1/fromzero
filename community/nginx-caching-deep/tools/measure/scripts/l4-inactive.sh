. "$(dirname "$0")/l4-common.sh"
echo "== (a) ask every 2 s while the origin is down"
cu "$U/short/x?case=sha$ID"
kill_origin
for i in $(seq 1 10); do sleep 2; cu "$U/short/x?case=sha$ID"; done
revive_origin
echo "== (b) no asking for 15 s while the origin is down"
cu "$U/short/x?case=shb$ID"
kill_origin
sleep 15
cu "$U/short/x?case=shb$ID"
revive_origin
