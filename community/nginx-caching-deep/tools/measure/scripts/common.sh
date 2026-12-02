# sourced by the other scripts. run prints "$ cmd" then the output of cmd (cmd is a shell string).
O=fzv-nginx-caching-deep-origin
N=fzv-nginx-caching-deep-nginx
U=http://localhost:18088
run() { printf "\$ %s\n" "$1"; sh -c "$1"; }
olines() { docker logs $O 2>&1 | wc -l; }
