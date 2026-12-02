. "$(dirname "$0")/common.sh"
# config e9, same URL under two locations: is the entry shared?
run "curl -s -D - -o /dev/null $U/v200/a?case=col | grep X-Cache"
run "curl -s -D - -o /dev/null $U/any/a?case=col | grep X-Cache"
run "curl -s -D - -o /dev/null $U/any/a?case=col2 | grep X-Cache"
run "curl -s -D - -o /dev/null $U/v200/a?case=col2 | grep X-Cache"
