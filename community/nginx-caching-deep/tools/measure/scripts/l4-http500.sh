. "$(dirname "$0")/l4-common.sh"
for loc in err err5; do cu "$U/$loc/x?case=h5$loc$ID"; done
sleep 3
ctl '?code=500'
for loc in err err5; do echo "== /$loc/ expired copy, origin answers 500"; cub "$U/$loc/x?case=h5$loc$ID"; done
ctl ''
for code in 503 404; do
  echo "== /err5/ fresh copy, expire, origin answers $code"
  cu "$U/err5/x?case=h5$code$ID"
  sleep 3
  ctl "?code=$code"
  cub "$U/err5/x?case=h5$code$ID"
  ctl ''
done
echo "== /err5/ after the 500 round, normal origin"
cub "$U/err5/x?case=h5err5$ID"
