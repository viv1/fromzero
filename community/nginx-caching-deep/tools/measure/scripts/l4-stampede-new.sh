. "$(dirname "$0")/l4-common.sh"
jitter 3
for loc in plain lock; do
  C=new$loc$ID
  rate "$U/$loc/x?case=$C" 50 0
  sleep 1
  answers $C
done
