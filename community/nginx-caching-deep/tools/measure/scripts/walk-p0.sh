# Walks Practical 0 from the published page: solutions are cut out of README.md, each command is logged exactly as run.
. ./env; P=$CACHE_PORT; N=$CACHE_NGINX; O=$CACHE_ORIGIN; C=$1; U=http://localhost:$P
c(){ local f=$C/33-p0-walk-$1.txt; shift; printf '$ %s\n' "$1" >> $f; bash -c "$1" >> $f 2>&1; }
curl -sfo lab http://localhost:8800/nginx-caching-deep/tools/lab; chmod +x lab
c setup "./lab setup p0"
c task1 "curl -s $U/products/1"; c task1 "curl -s $U/products/1"
python3 - $C <<'P'
import re,sys
s=open(sys.argv[1]+'/../labs/lab-00-a-cache-in-front/README.md').read()
open('nginx/api.conf','w').write(re.findall(r'```nginx\n(.*?)```',s,re.S)[0])
P
c task2 "docker exec $N nginx -t"; c task2 "docker exec $N nginx -s reload"; sleep 1
c task2 "curl -si $U/products/1"; c task2 "curl -si $U/products/1"
for i in 1 2; do c task2 "curl -s -o /dev/null -w '%{time_total}\n' $U/products/2"; done
c task3 "printf '%s' 'http://cache-origin:9000/products/1' | md5sum"
c task3 "docker exec $N find /var/cache/nginx/api -type f"
c task3 "docker exec $N strings /var/cache/nginx/api/f/71/dee4de6c7d9ae53f9c66151f7590c71f"
R="docker restart $O && until curl -sf $U/health; do sleep 1; done"
sed -i '/"Content-Type", "application\/json"/a\	w.Header().Set("Cache-Control", "max-age=5")' origin/main.go
c task4 "$R"
for d in 0 0 6; do c task4 "sleep $d; curl -si $U/products/30 | grep X-Cache"; done
sed -i '/"Cache-Control", "max-age=5"/a\	http.SetCookie(w, \&http.Cookie{Name: "visit", Value: "1"})' origin/main.go
c task5 "$R"; c task5 "curl -si $U/products/40"; c task5 "curl -si $U/products/40"
c task5 "docker logs --tail 3 $N"; c task5-check-broken "./lab check p0"
sed -i '/SetCookie/d' origin/main.go
c check "$R"; c check "./lab check p0"
