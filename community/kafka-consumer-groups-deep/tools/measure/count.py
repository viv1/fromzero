#!/usr/bin/env python3
"""count.py <file>: lines '<partition> <offset>'; per partition: lines, offset range, duplicates, missing (gaps)."""
import sys
from collections import defaultdict
seen = defaultdict(list)
for line in open(sys.argv[1]):
    p, o = line.split()
    seen[int(p)].append(int(o))
tl = td = tm = 0
for p in sorted(seen):
    offs = seen[p]; d = set(offs)
    dup = len(offs) - len(d); miss = (max(d) - min(d) + 1) - len(d)
    print(f"partition {p}: {len(offs)} lines, offsets {min(d)}-{max(d)}, {dup} duplicates, {miss} missing")
    tl += len(offs); td += dup; tm += miss
print(f"total: {tl} lines, {td} duplicates, {tm} missing")
