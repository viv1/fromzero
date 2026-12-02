. "$(dirname "$0")/l3-lib.sh"
C=$HOME/fromzero/.fz/scratch/nginx-caching-deep/measure-3/conf/api.conf
K=$HOME/fromzero/my-guides/nginx-caching-deep/tools/measure/nginx/l3-stale/api.conf
cp $C $C.orig.txt
U="$B/plain/account?case=stale&ms=10"
r -b session=alice "$U"
echo '$ sed -i "s|location /plain/     { |location /plain/     { proxy_no_cache \$cookie_session; |" api.conf; docker exec nginx nginx -s reload; sleep 1'
sed -i 's|location /plain/     { |location /plain/     { proxy_no_cache $cookie_session; |' $C
grep -n 'location /plain/' $C; cp $C $K
docker exec $N nginx -s reload 2>&1; sleep 1
r -b session=bob "$U"
r -b session=alice "$U"
cp $C.orig.txt $C; docker exec $N nginx -s reload 2>&1; echo "# config restored"
