# Walks Practical 1 as published (after ./lab reset p1): solutions cut out of README.md, each command logged exactly as run.
. ./env; P=$CACHE_PORT; N=$CACHE_NGINX; O=$CACHE_ORIGIN; C=$1; U=http://localhost:$P; R=$C/../labs/lab-01-keep-users-apart/README.md
# PFX names the capture files (default 71-p1-walk)
c(){ local f=$C/${PFX:-71-p1-walk}-$1.txt; shift; printf '$ %s\n' "$1" >> $f; bash -c "$1" >> $f 2>&1; }
edit(){ python3 - "$R" "$@" <<'P'
import re,sys
readme,what=sys.argv[1],sys.argv[2]
s=open(readme).read()
ng=re.findall(r'```nginx\n(.*?)```',s,re.S)
conf=open('nginx/api.conf').read()
if what=='task2':
    conf=conf.rstrip()[:-1].rstrip()+'\n\n'+ng[0]+'}\n'
elif what=='task4':
    conf=conf.replace('server {', ng[1]+'\nserver {\n'+ng[2],1)
elif what=='task5':
    conf=conf.replace('    listen 80;\n','    listen 80;\n'+ng[3],1)
elif what=='no_cache_off':
    conf=re.sub(r'\n\s*proxy_no_cache[^\n]*','',conf)
elif what=='no_cache_on':
    conf=conf.replace('    proxy_cache_bypass $logged_in;\n','    proxy_cache_bypass $logged_in;\n    proxy_no_cache     $logged_in;\n')
open('nginx/api.conf','w').write(conf)
P
}
H="until curl -sf $U/health; do sleep 1; done"
curl -sfo lab http://localhost:8800/nginx-caching-deep/tools/lab; chmod +x lab
c reset "./lab reset p1 --yes"
c check-before "./lab check p1"
c setup "./lab setup p1"
c task1 "curl -si -b session=alice $U/account"; c task1 "curl -si -b session=bob $U/account"
edit task2; c task2 "docker exec $N nginx -t"; c task2 "docker exec $N nginx -s reload"; sleep 1
c task2 "curl -si -b session=alice $U/account | grep -E 'X-Cache|user'"; c task2 "curl -si -b session=bob $U/account | grep -E 'X-Cache|user'"; c task2 "curl -si $U/account | grep -E 'X-Cache|user'"
sed -i 's|^\(\tw.Header().Set("Content-Type", "application/json")\)|\1\n\tw.Header().Set("Cache-Control", "private")|' origin/account.go
c task3 "docker restart -t 1 $O && $H"
c task3 "curl -si -b session=bob $U/account | grep -E 'X-Cache|user'"
c task3 "docker exec $N find /var/cache/nginx/api -type f -delete"
c task3-after "curl -si -b session=alice $U/account | grep -E 'X-Cache|user'"; c task3-after "curl -si -b session=bob $U/account | grep -E 'X-Cache|user'"
edit task4; c task4 "docker exec $N nginx -t"; c task4 "docker exec $N nginx -s reload"; sleep 1
for a in '-b session=alice' '' ''; do c task4 "curl -si $a $U/products/50 | grep X-Cache"; done
c task5-hang "curl -s -o /dev/null $U/products/1"; sleep 6
c task5-hang "docker stop -t 1 $O"; c task5-hang "curl -m 10 -s -o /dev/null -w '%{http_code} %{time_total}\n' $U/products/1"
c task5-hang "docker exec $N nginx -t"
c task5 "docker start $O && $H"
edit task5; c task5 "docker exec $N nginx -t"; c task5 "docker exec $N nginx -s reload"; sleep 1
c task5 "curl -s -o /dev/null $U/products/keep"; sleep 6; c task5 "docker stop -t 1 $O"
for i in 1 2 3; do c task5-stale "curl -s -o /dev/null -D - -w '%{time_total}\n' $U/products/keep | grep -E 'HTTP|X-Cache|^0'"; c task5-stale "curl -s -o /dev/null -w '%{http_code} %{time_total}\n' -b session=alice $U/account"; sleep 1; done
c task5-start "docker start $O && $H"
python3 - <<'P'
s=open('origin/account.go').read()
i=s.index('func recommendations')
s=s[:i]+s[i:].replace('\tw.Header().Set("Cache-Control", "private")\n','',1)
open('origin/account.go','w').write(s)
P
edit no_cache_off
c task6 "docker restart -t 1 $O && $H"; c task6 "docker exec $N nginx -s reload"; sleep 1
c task6 "curl -si -b session=alice $U/recommendations | grep -E 'X-Cache|user'"; c task6 "curl -si $U/recommendations | grep -E 'X-Cache|user'"
c task6-check-broken "./lab check p1"
python3 - <<'P'
s=open('origin/account.go').read()
i=s.index('func recommendations')
a='\tw.Header().Set("Content-Type", "application/json")\n'
s=s[:i]+s[i:].replace(a,a+'\tw.Header().Set("Cache-Control", "private")\n',1)
open('origin/account.go','w').write(s)
P
edit no_cache_on
c check "docker restart -t 1 $O && $H"; c check "docker exec $N nginx -s reload"; sleep 1
c check "docker exec $N find /var/cache/nginx/api -type f -delete"
c check "./lab check p1"; c check "docker stop -t 1 $O"; c check "./lab check p1"; c check "docker start $O && $H"
