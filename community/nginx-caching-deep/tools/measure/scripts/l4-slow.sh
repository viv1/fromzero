. "$(dirname "$0")/l4-common.sh"
for loc in err erronly; do cu "$U/$loc/x?case=slow$loc$ID"; done
sleep 3
jitter 3
ctl '?ms=5000'
for loc in err erronly; do
  echo "== /$loc/ expired copy, origin takes 5 s, proxy_read_timeout 2s"
  cu "$U/$loc/x?case=slow$loc$ID"
done
ctl ''
