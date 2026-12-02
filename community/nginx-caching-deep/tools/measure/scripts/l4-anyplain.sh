. "$(dirname "$0")/l4-common.sh"
echo "== /any/ (proxy_cache_valid any 10s, no 200 rule here)"
cub "$U/any/x?case=any$ID"
sleep 3
echo "# 3 s later:"
cu "$U/any/x?case=any$ID"
sleep 8
echo "# 11 s after the copy; origin answers 500:"
ctl '?code=500'
for i in 1 2; do cub "$U/any/x?case=any$ID"; done
ctl ''
echo "# origin normal again:"
cub "$U/any/x?case=any$ID"
sleep 11
echo "# 11 s later:"
cub "$U/any/x?case=any$ID"
echo "== /any5/ (200 2s, any 10s, use_stale http_500)"
cub "$U/any5/x?case=anyfive$ID"
sleep 3
ctl '?code=500'
for i in 1 2; do cub "$U/any5/x?case=anyfive$ID"; done
ctl ''
echo "# origin normal again:"
cub "$U/any5/x?case=anyfive$ID"
