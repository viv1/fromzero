. "$(dirname "$0")/l4-common.sh"
for loc in plain erronly err; do cu "$U/$loc/x?case=ref$loc$ID"; done
sleep 3
kill_origin
for loc in plain erronly err; do
  echo "== /$loc/ expired copy, connection refused"
  for i in 1 2 3; do cu "$U/$loc/x?case=ref$loc$ID"; done
done
echo "== /err/ never cached"
for i in 1 2 3; do cu "$U/err/x?case=refnever$ID"; done
revive_origin
echo "== origin back"
for loc in plain erronly err; do cu "$U/$loc/x?case=ref$loc$ID"; done
