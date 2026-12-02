import os, pty, sys, time, subprocess
# run ./kafka producer on a real terminal, press Ctrl-C after 8 s, then look at what still runs in the broker
def n(): return subprocess.run(["docker","top",os.environ["KCG_PREFIX"]+"-1"],capture_output=True,text=True).stdout.count("ProducerPerformance")
print("ProducerPerformance processes in the broker before:", n(), flush=True)
pid, fd = pty.fork()
if pid == 0:
    os.execvp("./kafka", ["./kafka","kafka-producer-perf-test","--topic","orders","--num-records","360000","--throughput","100","--record-size","100","--producer-props","partitioner.class=org.apache.kafka.clients.producer.RoundRobinPartitioner"])
time.sleep(8); print("while running:", n(), flush=True)
os.write(fd, b"\x03"); time.sleep(2)
try: print("terminal:", os.read(fd, 4000).decode()[-300:].strip(), flush=True)
except OSError: pass
print("CLI exit:", os.waitpid(pid, os.WNOHANG), flush=True)
for t in (3, 15): time.sleep(t); print(f"after Ctrl-C, {t} s more:", n(), flush=True)
