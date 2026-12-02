#!/usr/bin/env python3
"""analyze.py <capture-prefix-with-run, e.g. 02-r3-se-1> <eager|coop> [members...]: from one run's captures (driver + member files),
revoke -> next assigned per member (eager), or each moved partition's revoke on w1/s2/w2 -> w3's assignment (coop), in ms."""
import re, sys, json
CAP = "~/fromzero/my-guides/kafka-consumer-groups-deep/captures"
pre, kind = sys.argv[1], sys.argv[2]
old = sys.argv[3:] or ["w1", "s2"]
def ms(t):
    h, m, s, f = re.match(r"(\d\d):(\d\d):(\d\d)\.(\d\d\d)", t).groups(); return ((int(h)*60+int(m))*60+int(s))*1000+int(f)
drv = open(f"{CAP}/{pre}-driver.txt").read()
T3 = ms(re.search(r"T3 (\S+)", drv).group(1)); STOP = ms(re.search(r"(\S+) driver stop all", drv).group(1))
ok = re.search(r"had-partitions-before-w3 = (\w+)", drv).group(1)
def events(name):
    out = []
    for n, line in enumerate(open(f"{CAP}/{pre}-{name}.txt"), 1):
        m = re.match(r"(\d\d:\d\d:\d\d\.\d\d\d) \S+ (revoked|assigned|lost)\s+\[([\d, ]*)\]", line)
        if m: out.append((ms(m.group(1)), m.group(2), [int(x) for x in m.group(3).split(",") if x.strip()], n))
    return out
w3 = events("w3")
print(f"{pre} {kind}: w3 started {T3 - T3} ms; all members had partitions before w3: {ok}")
for a in w3:
    if a[1] == "assigned": print(f"  w3 assigned {a[2]} at +{a[0]-T3} ms (w3 file line {a[3]})")
for name in old:
    ev = [e for e in events(name) if T3 <= e[0] < STOP]
    if kind == "eager":
        rv = [e for e in ev if e[1] == "revoked"]
        if not rv: print(f"  {name}: no revoke after w3 start"); continue
        r = rv[0]; nxt = [e for e in events(name) if e[1] == "assigned" and e[0] >= r[0] and e[0] < STOP]
        if not nxt: print(f"  {name}: revoked {r[2]} at +{r[0]-T3} ms (line {r[3]}), never assigned again before stop"); continue
        print(f"  {name}: revoked +{r[0]-T3} ms (line {r[3]}) -> next assigned {nxt[0][2]} +{nxt[0][0]-T3} ms (line {nxt[0][3]}): {nxt[0][0]-r[0]} ms")
    else:
        for e in ev:
            if e[1] == "revoked" and e[2]:
                for p in e[2]:
                    a = [x for x in w3 if x[1] == "assigned" and p in x[2] and x[0] >= e[0] - 5]
                    print(f"  {name}: partition {p} revoked +{e[0]-T3} ms (line {e[3]}) -> w3 assigned " + (f"+{a[0][0]-T3} ms (w3 line {a[0][3]}): {a[0][0]-e[0]} ms" if a else "never before stop"))
