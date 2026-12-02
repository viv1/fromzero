#!/usr/bin/env python3
"""ctrlc.py: ./kafka kafka-producer-perf-test in a pty, Ctrl-C (\\x03 written to the pty) after 6 s, 5 s later: is the producer still in broker 1?"""
import os, pty, select, subprocess, sys, time
P = os.environ["KCG_PREFIX"]
S = os.path.dirname(os.path.realpath(__file__))
cmd = ["./kafka", "kafka-producer-perf-test", "--topic", "orders", "--num-records", "100000", "--throughput", "50", "--record-size", "100"]
pid, fd = pty.fork()
if pid == 0:
    os.chdir(S); os.execvp(cmd[0], cmd)
buf = b""; t0 = time.time(); sent = False; end = None; code = None
def pump(sec):
    global buf
    t = time.time()
    while time.time() - t < sec:
        r, _, _ = select.select([fd], [], [], 0.1)
        if r:
            try: d = os.read(fd, 4096)
            except OSError: return False
            if not d: return False
            buf += d
    return True
pump(6)
print("--- sending Ctrl-C (\\x03) to the pty at +%.1f s" % (time.time() - t0)); os.write(fd, b"\x03")
alive = pump(5)
w = os.waitpid(pid, os.WNOHANG)
print("--- pty output (%d bytes), CR shown as \\r:" % len(buf))
print(buf.decode(errors="replace").replace("\r", "\\r").rstrip()[-600:])
print("--- ./kafka client exited:", "yes, status %s" % w[1] if w[0] else "no, still running")
r = subprocess.run(["docker", "exec", f"{P}-1", "pgrep", "-fa", "throughput 50"], capture_output=True, text=True)
print("--- docker exec broker-1 pgrep -fa 'throughput 50': exit", r.returncode); print(r.stdout[:200].strip() or "(no process)")
still = r.returncode == 0
print("--- RESULT: ProducerPerformance with --throughput 50 still runs in broker 1:", "YES" if still else "NO")
if still:
    subprocess.run(["docker", "exec", f"{P}-1", "pkill", "-f", "throughput 50"]); print("--- (killed it: pkill -f 'throughput 50' in broker 1)")
if not w[0]:
    try: os.kill(pid, 9)
    except OSError: pass
    try: os.waitpid(pid, 0)
    except OSError: pass
