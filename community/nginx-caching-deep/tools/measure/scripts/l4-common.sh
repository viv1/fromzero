# Shared by the l4-*.sh scripts (lesson 4 measurements). Source it: . l4-common.sh RUN
S=${L4_SCRATCH:-$HOME/fromzero/.fz/scratch/nginx-caching-deep/measure-4}
O=fzv-nginx-caching-deep-m4-origin
U=http://127.0.0.1:18094
RATE=$S/rate/rate-bin
RUN=${1:-1}
ID=$(date +%H%M%S)r$RUN
FMT='code=%{http_code} status=%header{x-cache-status} time=%{time_total}\n'
ctlq() { docker exec $O wget -qO- "http://127.0.0.1:9000/ctl$1" >/dev/null 2>&1; }   # silent reset
ctl() { echo "\$ docker exec $O wget -qO- 'http://127.0.0.1:9000/ctl$1'"; docker exec $O wget -qO- "http://127.0.0.1:9000/ctl$1"; }
q() { local a o=; for a in "$@"; do case $a in *[\&\ \"]*) o="$o '$a'";; *) o="$o $a";; esac; done; printf '%s' "$o"; }
cu() { echo "\$ curl -s -o /dev/null -w '$FMT'$(q "$@")"; curl -s -o /dev/null -w "$FMT" "$@"; }
cub() { echo "\$ curl -s -w '$FMT'$(q "$@")"; curl -s -w "$FMT" "$@"; }
rate() { echo "\$ rate$(q "$@")"; $RATE "$@"; }
answers() { echo "\$ docker logs $O 2>&1 | grep -cE 'case=$1[ &]'"; docker logs $O 2>&1 | grep -cE "case=$1[ &]"; }
showlog() { echo "\$ docker logs $O 2>&1 | grep -E 'case=$1[ &]' | sed 's/^[0-9/]* [0-9:]* //'"; docker logs $O 2>&1 | grep -E "case=$1[ &]" | sed 's/^[0-9/]* [0-9:]* //'; }
jitter() { local n=$((RANDOM % ${1:-3})); echo "# random wait $n s"; sleep $n; }
ready() { until docker exec $O wget -qO- http://127.0.0.1:9000/health >/dev/null 2>&1; do sleep 0.3; done; }
kill_origin() { echo "\$ docker exec $O sh -c 'touch /tmp/stop; kill \$(pidof o)'"; docker exec $O sh -c 'touch /tmp/stop; kill $(pidof o)'; sleep 0.3; }
revive_origin() { echo "\$ docker exec $O rm /tmp/stop"; docker exec $O rm -f /tmp/stop; ready; }
stop_origin() { echo "\$ docker stop -t 1 $O"; docker stop -t 1 $O >/dev/null; }
start_origin() { echo "\$ docker start $O"; docker start $O >/dev/null; ready; }
ctlq ""
