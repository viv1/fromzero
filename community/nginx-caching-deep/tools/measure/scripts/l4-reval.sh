. "$(dirname "$0")/l4-common.sh"
echo "== /reval/ etag=v1, origin does the work first (500 ms)"
C=rv$ID
cub "$U/reval/x?etag=v1&case=$C"
sleep 3
cub "$U/reval/x?etag=v1&case=$C"
showlog $C
echo "== /reval/ etag=v1 cheap=1"
C=rvc$ID
cub "$U/reval/x?etag=v1&cheap=1&case=$C"
sleep 3
cub "$U/reval/x?etag=v1&cheap=1&case=$C"
echo "# at once:"
cub "$U/reval/x?etag=v1&cheap=1&case=$C"
sleep 3
echo "# 3 s later:"
cub "$U/reval/x?etag=v1&cheap=1&case=$C"
showlog $C
echo "== /plain/ etag=v1 (no proxy_cache_revalidate)"
C=rvp$ID
cu "$U/plain/x?etag=v1&case=$C"
sleep 3
cu "$U/plain/x?etag=v1&case=$C"
showlog $C
echo "== client sends If-None-Match"
C=rvh$ID
cu "$U/reval/x?etag=v1&case=$C"
cu -H 'If-None-Match: "v1"' "$U/reval/x?etag=v1&case=$C"
echo "# MISS at /plain/ with the header:"
C=rvm$ID
cu -H 'If-None-Match: "v1"' "$U/plain/x?etag=v1&case=$C"
showlog $C
