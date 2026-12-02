. "$(dirname "$0")/l4-common.sh"
for loc in plain upd bg; do
  C=first$loc$ID
  echo "== /$loc/"
  cu "$U/$loc/x?case=$C"
  sleep 3
  echo "# copy expired; first user:"
  cu "$U/$loc/x?case=$C"
  sleep 1
  echo "# 1 s later:"
  cu "$U/$loc/x?case=$C"
done
