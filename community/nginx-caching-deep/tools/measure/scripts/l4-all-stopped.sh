. "$(dirname "$0")/l4-common.sh"
for loc in all bg; do cu "$U/$loc/x?case=as$loc$ID"; done
sleep 3
jitter 3
stop_origin
for loc in all bg; do
  echo "== /$loc/ expired copy, origin stopped"
  for i in 1 2 3; do cu "$U/$loc/x?case=as$loc$ID"; sleep 1; done
done
start_origin
echo "== origin back"
for loc in all bg; do cu "$U/$loc/x?case=as$loc$ID"; done
