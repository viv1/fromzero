. "$(dirname "$0")/l4-common.sh"
for loc in plain lock upd bg; do
  C=exp$loc$ID
  echo "== /$loc/"
  cu "$U/$loc/x?case=$C"
  sleep 3
  jitter 3
  rate "$U/$loc/x?case=$C" 50 0
  sleep 2
  answers $C
done
