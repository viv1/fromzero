. "$(dirname "$0")/l4-common.sh"
C=lsh$ID
echo "== /locksh/ (lock_timeout 1s), origin takes 3 s"
rate "$U/locksh/x?case=$C&ms=3000" 10 0
answers $C
cu "$U/locksh/x?case=$C&ms=3000"
sleep 3
C=lag$ID
echo "== /lockage/ (lock_age 1s, lock_timeout 10s), origin takes 3 s"
rate "$U/lockage/x?case=$C&ms=3000" 10 0
answers $C
showlog $C
