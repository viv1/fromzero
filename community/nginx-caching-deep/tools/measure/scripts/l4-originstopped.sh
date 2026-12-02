. "$(dirname "$0")/l4-common.sh"
for loc in err erronly plain; do cu "$U/$loc/x?case=stop$loc$ID"; done
sleep 3
jitter 3
stop_origin
for loc in err erronly plain; do
  echo "== /$loc/ expired copy, origin stopped"
  for i in 1 2 3; do cu "$U/$loc/x?case=stop$loc$ID"; done
done
echo "== /err/ never cached, origin stopped"
for i in 1 2 3; do cu "$U/err/x?case=stopnever$ID"; done
start_origin
echo "== origin back"
for loc in err erronly plain; do
  echo "== /$loc/"
  for i in 1 2; do cu "$U/$loc/x?case=stop$loc$ID"; done
done
