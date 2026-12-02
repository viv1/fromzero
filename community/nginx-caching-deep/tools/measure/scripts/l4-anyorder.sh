. "$(dirname "$0")/l4-common.sh"
# /any6/ is /any5/ with the two proxy_cache_valid lines swapped (200 2s first, then any 10s); added to the scratch copy of the config only
echo "== /any6/ (200 2s, then any 10s, use_stale http_500)"
cub "$U/any6/x?case=anysix$ID"
sleep 3
ctl '?code=500'
for i in 1 2; do cub "$U/any6/x?case=anysix$ID"; done
ctl ''
echo "# origin normal again:"
cub "$U/any6/x?case=anysix$ID"
