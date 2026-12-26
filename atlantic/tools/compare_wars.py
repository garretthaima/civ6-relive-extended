"""python -I compare_wars.py <base prefix> <test prefix>... : prefix-*.json are results.json files of war.py.
Prints means, then differences +- standard error (wars from one land grab count as one sample). * = more than 2.5 errors; the rest is noise."""
import json, sys, glob, statistics as st, collections
H = ['sea', 'home%', 'people%', 'ahead%', 'ships0', 'taken', 'lost', 'out%', 'people', 'cities']
def load(p):
    o = collections.defaultdict(lambda: collections.defaultdict(list)); files = sorted(glob.glob(p+'-[0-9]*.json'))
    if not files: sys.exit('no files for '+p)
    for f in files:
        for n, rows in json.load(open(f)).items():
            for x in rows: x = x[:]; x[3] *= 100; o[n][f, x[10]].append(x)
    return o
def mean(c, i):
    m = [sum(x[i] for x in v) for v in c.values()]; k = [len(v) for v in c.values()]; mu = sum(m)/sum(k); g = len(m)
    return mu, (sum((a-mu*b)**2 for a, b in zip(m, k))*g/(g-1))**.5/sum(k)
B = load(sys.argv[1]); print('wars per country', sum(map(len, next(iter(B.values())).values()))); print(' '*20, *[f'{h:>8}' for h in H])
for n in sorted(B, key=lambda n: -mean(B[n], 3)[0]): print(f'{n[:20]:20}', *[f'{mean(B[n], i)[0]:8.1f}' for i in range(10)])
for p in sys.argv[2:]:
    T = load(p); print('test', p.split('/')[-1])
    for n in B:
        d = [(a[0]-b[0], (a[1]**2+b[1]**2)**.5) for i in range(10) for a, b in [(mean(T[n], i), mean(B[n], i))]]
        if any(abs(a) > 2.5*s for a, s in d): print(f'  {n[:18]:18}', *[f"{h} {a:+.1f}({s:.1f}){'*' if abs(a) > 2.5*s else ''}" for h, (a, s) in zip(H, d)])
