. "$(dirname "$0")/l4-common.sh"
C=all$ID
$RATE "$U/all/x?case=$C&ms=500" 20 30 > $S/all-rate.txt 2>&1 &
RP=$!
echo "\$ rate '$U/all/x?case=$C&ms=500' 20 30   (in the background)"
sleep 8;  echo "# 8 s:"; ctl '?code=500'
sleep 8;  echo "# 16 s:"; kill_origin
sleep 8;  echo "# 24 s:"; revive_origin
wait $RP
cat $S/all-rate.txt
answers $C
