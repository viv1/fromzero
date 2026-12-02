# drv.sh: helpers for the walk
S=~/fromzero/.fz/scratch/kafka-consumer-groups-deep/walk-p0
CAP=~/fromzero/my-guides/kafka-consumer-groups-deep/captures
export KCG_PREFIX=fzv-kafka-consumer-groups-deep-walk0
P=$KCG_PREFIX
W=$(cat $S/tz 2>/dev/null)
# start NAME capture-what args...: ./run in the background, output to a capture
start() { n=$1; f=$CAP/00-walk2-p0-$2.txt; shift 2; (cd $S; { echo "$ NAME=$n ./run Watcher.java $*"; NAME=$n ./run Watcher.java "$@"; } > $f 2>&1 </dev/null) & eval "PID_$n=$!"; }
stopm() { for n in "$@"; do docker kill -s INT $P-run-$n >/dev/null 2>&1; done; wait; }   # Ctrl-C (SIGINT), then wait until they exit
