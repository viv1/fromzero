import sys,json,re
# (a helper the lesson 3 measurer wrote: 03-r2-c-auto-gaps-*.txt, 03-r2-c-autoslow-gaps-*.txt)
# gaps.py <records capture>: distinct commitTimestamps (ms) of partition 0 and gaps between them
ts=[]
for l in open(sys.argv[1]):
    if l.startswith('{'):
        d=json.loads(l)
        if d['key']['data'].get('partition')==0: ts.append(d['value']['data']['commitTimestamp'])
ts=sorted(set(ts))
g=[b-a for a,b in zip(ts,ts[1:])]
print(len(ts),"commits of partition 0; gaps ms:",g)
if g: print("min",min(g),"max",max(g))
