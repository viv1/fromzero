. "$(dirname "$0")/l3-lib.sh"
C='h=Set-Cookie:session%3Dalice'
U="$B/plain/login?case=setcookie&ms=10&$C"; r "$U"; r "$U"
U="$B/ignset/login?case=setcookie&ms=10&$C"; r -b session=alice "$U"; r -b session=bob "$U"
U="$B/ignhide/login?case=setcookie&ms=10&$C"; r -b session=alice "$U"; r -b session=bob "$U"
sh_ "for f in \$(grep -la ignhide/login \$(find /var/cache/nginx/api -type f)); do echo \$f; strings \$f; done"
sh_ "grep -lai set-cookie \$(grep -la ignhide/login \$(find /var/cache/nginx/api -type f)) | wc -l"
