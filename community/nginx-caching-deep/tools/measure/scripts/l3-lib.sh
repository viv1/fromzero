# Helpers for the lesson 3 measurements: r prints "$ curl ..." then runs it; files lists cache files for one ?case=
B=http://localhost:18093
N=fzv-nginx-caching-deep-m3-nginx
q() { local o=; for a in "$@"; do case "$a" in *[!A-Za-z0-9_./:=%,-]*) o="$o '$a'";; *) o="$o $a";; esac; done; echo "$o"; }
r() { echo "\$ curl -si$(q "$@")"; curl -si "$@"; echo; }
sh_() { echo "\$ docker exec $N sh -c '$1'"; docker exec $N sh -c "$1"; echo; }
total() { sh_ 'find /var/cache/nginx/api -type f | wc -l'; }
files() { # $1 = text that appears in the cache key
  sh_ "grep -la $1 \$(find /var/cache/nginx/api -type f) | wc -l"
  sh_ "for f in \$(grep -la $1 \$(find /var/cache/nginx/api -type f)); do echo \$f; strings \$f | head -${2:-3}; done"; }
