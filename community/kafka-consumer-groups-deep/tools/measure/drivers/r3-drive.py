#!/usr/bin/env python3
"""drive.py: one run of a rebalance experiment (members as containers via ./run, output in the course's captures/).
usage: drive.py <kind eager|coop|plain> <group> <capture-prefix> <s2 slow|committer:N|none> <amax> <bmax> <secs after w3 start>
Each member's capture: first line '$ <command>', then its output. Prints its own timeline (UTC clock, as the containers')."""
import os, random, re, subprocess, sys, time
from datetime import datetime, timezone
kind, g, pre, s2, amax, bmax, after = sys.argv[1:8]
amax, bmax, after = float(amax), float(bmax), float(after)
P = os.environ["KCG_PREFIX"]
S = os.path.dirname(os.path.realpath(__file__))
CAP = "~/fromzero/my-guides/kafka-consumer-groups-deep/captures"
procs = {}
def now(): return datetime.now(timezone.utc).strftime("%H:%M:%S.%f")[:-3]
def log(m): print(f"{now()} driver {m}", flush=True)
cfg = []
if kind == "coop": cfg.append("partition.assignment.strategy=org.apache.kafka.clients.consumer.CooperativeStickyAssignor")
if kind == "plain": cfg.append("partition.assignment.strategy=org.apache.kafka.clients.consumer.CooperativeStickyAssignor")
else: cfg.insert(0, "auto.offset.reset=earliest")
def start(name, prog, extra):
    n = f"{g}-{name}"
    cmd = f"NAME={n} ./run {prog} {g} {name} " + " ".join(extra)
    cmd = cmd.strip()
    path = f"{CAP}/{pre}-{name}.txt"
    f = open(path, "w"); f.write("$ " + cmd + "\n"); f.flush()
    procs[name] = (subprocess.Popen(cmd, shell=True, cwd=S, stdout=f, stderr=subprocess.STDOUT), n, path)
    log(f"start {name}")
def text(name): return open(procs[name][2]).read()
def wait(name, rx, minc=1, timeout=120):
    t = time.time()
    while time.time() - t < timeout:
        if len(re.findall(rx, text(name))) >= minc: return True
        time.sleep(0.1)
    log(f"TIMEOUT waiting {name} for {rx}"); return False
ok = True
try:
    if s2 != "none":
        if s2 == "slow": start("s2", "Slow.java", cfg)
        else: start("s2", "Committer.java", ["after", f"/work/{g}-s2.out", "work.ms=10"] + cfg + [f"max.poll.records={s2.split(':')[1]}"])
        ok &= wait("s2", r"(read|processed|polled) [1-9]")
        a = round(random.uniform(0, amax), 3); log(f"s2 reads; random wait a = {a} s"); time.sleep(a)
        start("w1", "Watcher.java", cfg)
        ok &= wait("w1", r"assigned \[\d")
        if kind != "plain": ok &= wait("s2", r"assigned \[\d", 2 if kind == "eager" else 1)
        log("w1 has partitions")
        time.sleep(8)
    else:
        start("w1", "Watcher.java", cfg); ok &= wait("w1", r"assigned \[\d"); ok &= wait("w1", r"read [1-9]")
        start("w2", "Watcher.java", cfg); ok &= wait("w2", r"assigned \[\d"); log("w1 and w2 have partitions"); time.sleep(8)
    b = round(random.uniform(0, bmax), 3); log(f"random wait b = {b} s"); time.sleep(b)
    log("w3 start requested"); start("w3", "Watcher.java", cfg)
    t3 = now(); log(f"T3 {t3}")
    time.sleep(after)
finally:
    log("stop all")
    for name, (p, n, path) in procs.items():
        subprocess.run(["docker", "kill", "-s", "INT", f"{P}-run-{n}"], capture_output=True)
    for name, (p, n, path) in procs.items():
        try: p.wait(30)
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "rm", "-f", f"{P}-run-{n}"], capture_output=True); log(f"{name} forced")
    log(f"done; all-members-had-partitions-before-w3 = {ok}")
