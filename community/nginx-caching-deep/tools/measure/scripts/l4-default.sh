. "$(dirname "$0")/l4-common.sh"
cu "$U/default/x?case=def$ID"
sleep 3
stop_origin
echo "== /default/ (connect timeout 60s), expired copy, origin stopped"
cu -m 130 "$U/default/x?case=def$ID"
start_origin
echo "== origin back"
for i in 1 2; do cu "$U/default/x?case=def$ID"; done
