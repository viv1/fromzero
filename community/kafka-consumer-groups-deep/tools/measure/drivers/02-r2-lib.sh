export KCG_PREFIX=fzv-kafka-consumer-groups-deep-m8
S=~/fromzero/.fz/scratch/kafka-consumer-groups-deep/measure-8
CAP=~/fromzero/my-guides/kafka-consumer-groups-deep/captures
P=02-r2-
# start <prog> <group> <name> <capfile> [cfg...]
start() { local prog=$1 g=$2 n=$3 f=$CAP/$4; shift 4
  local cmd="NAME=$n ./run $prog.java $g $n $*"
  ( cd $S; { echo "\$ $cmd"; NAME=$n ./run $prog.java $g $n "$@"; } </dev/null > $f 2>&1 & ) ; }
stopall() { for n in "$@"; do docker stop -t 10 fzv-kafka-consumer-groups-deep-m8-run-$n >/dev/null 2>&1; done; }
waitparts() { # file: wait for "assigned [x" nonempty
  for k in $(seq 1 60); do grep -q 'assigned \[[0-9]' $CAP/$1 && return; sleep 1; done; }
