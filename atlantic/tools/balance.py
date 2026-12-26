"""Compares the countries' starts on the map that check_map.py saved. Not a game simulation.
usage: python -I balance.py <map.json> "ALLY,ALLY" "ENEMY,ENEMY" "NEUTRAL,NEUTRAL" [nominors] [cap=25]"""
import json, sys, heapq, statistics as st, collections
d = json.load(open(sys.argv[1])); A, B, N = [[c for c in a.split(',') if c] for a in sys.argv[2:5]]; nominors = 'nominors' in sys.argv; CAP = int(([a[4:] for a in sys.argv if a.startswith('cap=')] or [25])[0])
side = {c: s for s, l in (('A', A), ('B', B), ('N', N)) for c in l}
T = {(x, y): t for x, y, t, f, r in d['T']}; F = {(x, y): f for x, y, t, f, r in d['T']}
def nb(p): x, y = p; o = y % 2; return [q for q in ((x+1,y),(x+o,y-1),(x-1+o,y-1),(x-1,y),(x-1+o,y+1),(x+o,y+1)) if q in T]
fresh, river = set(), set()
for x, y, t, f, r in d['T']:
    for i, q in enumerate(((x-1+y%2,y-1), (x+1,y), (x+y%2,y-1))):   # the river's other bank
        if r[2*i]: fresh.add((x, y)); fresh.add(q); river.add(((x, y), q)); river.add((q, (x, y)))
water = lambda p: T[p] >= 15; mount = lambda p: T[p] < 15 and T[p] % 3 == 2
def hexd(a, b): f = lambda p: (p[0]-(p[1]-(p[1]&1))//2, p[1]); (q1, r1), (q2, r2) = f(a), f(b); return max(abs(q1-q2), abs(r1-r2), abs(q1+r1-q2-r2))
# Relive's own tile yields
FOOD = {0:2,1:2,3:1,4:1,9:1,10:1,15:1,16:1}; PROD = {1:1,3:1,4:2,10:1,13:1,7:1}; FF = {2:1,5:2}; FP = {3:1}
def val(p): return 0 if mount(p) or F[p] == 1 else FOOD.get(T[p],0)+PROD.get(T[p],0)+FF.get(F[p],0)+FP.get(F[p],0)+(.5 if T[p] == 15 else 0)
def disc(p, n):
    seen = {p}; edge = [p]
    for _ in range(n): edge = [q for e in edge for q in nb(e) if q not in seen and not seen.add(q)]
    return seen
def travel(s, sea=True):
    best = {s: 0}; h = [(0, s)]
    while h:
        c, p = heapq.heappop(h)
        if c > best[p]: continue
        for q in nb(p):
            if mount(q) or F[q] == 1 or (water(q) and not sea): continue
            # Relive's movement costs; crossing a river, or getting on and off ships, costs 3 more
            k = (1 if T[q] == 15 else 2) if water(q) else (2 if T[q] in (6,7,12,13) else 1)+(T[q] % 3 == 1)+{2:1,3:1,5:2}.get(F[q], 0)
            k += 3*(water(q) != water(p))+3*((p, q) in river)
            if c+k < best.get(q, 1e9): best[q] = c+k; heapq.heappush(h, (c+k, q))
    return best
maj = {c: (x, y) for c, x, y, m in d['starts'] if m}; minors = [] if nominors else [(x, y) for c, x, y, m in d['starts'] if not m]
assert set(maj) == set(side), set(maj) ^ set(side)
D = {c: travel(p) for c, p in maj.items()}; L = {c: travel(p, False) for c, p in maj.items()}
taken = {q for m in minors for q in disc(m, 2)}
owner = {}
for p in T:
    if water(p) or mount(p) or p in taken: continue
    c = min(D, key=lambda c: D[c].get(p, 1e9))
    if sum(D[k].get(p, 1e9) == D[c].get(p, 1e9) for k in D) > 1: continue       # a tie belongs to nobody
    if D[c].get(p, 1e9) <= CAP: owner[p] = c
res = collections.defaultdict(list); [res[k[9:]].append((int(x), int(y))) for x, y, k in d['res']]
KEYS = ['COAL','IRON','NITER','HORSES','OIL','ALUMINUM','RUBBER','TUNGSTEN','CHROMIUM','URANIUM']
rows, placed = {}, list(maj.values())+minors
for c, s in maj.items():
    home = sum(sorted((val(p) for p in disc(s, 3)-{s}), reverse=True)[:12])
    cities = [s]
    for p in sorted((p for p in owner if owner[p] == c), key=lambda p: (D[c][p], p)):
        if F[p] != 5 and (p in fresh or any(water(q) for q in nb(p))) and all(hexd(p, q) >= 5 for q in placed):
            if sum(sorted((val(q) for q in disc(p, 2)-{p}), reverse=True)[:8]) >= 20: cities.append(p); placed.append(p)
    foes = [e for e in maj if e != c and ('N' in (side[e], side[c]) or side[e] != side[c])]
    enemy = [e for e in maj if side[e] != side[c] and 'N' not in (side[e], side[c])]
    own = {k: sum(owner.get(p) == c for p in res[k]) for k in KEYS}
    near = {k: min((D[c].get(p, 999) for p in res[k] if p not in taken), default=999) for k in KEYS}
    e = min(enemy, key=lambda e: D[c].get(maj[e], 999), default=None)
    le = [x for x in enemy if L[c].get(maj[x], 999) <= 30]
    rows[c] = dict(home=home, cities=len(cities), land=sum(o == c for o in owner.values()), own=own, near=near, e=e, ed=D[c].get(maj[e], 999) if e else None, le=le, rival=min((hexd(s, maj[x]) for x in maj if x != c)))
print('country side home citySites land | '+' '.join(k[:4] for k in KEYS)+' | nearest enemy(cost) enemies<=30 by land | nearest major')
for c in A+B+N:
    r = rows[c]; print(f"{c[:20]:20} {side[c]} {r['home']:5.1f} {r['cities']:3} {r['land']:5} | "+' '.join(f"{r['own'][k]}/{r['near'][k]:<3}" for k in KEYS)+f" | {r['e']}({r['ed']}) {len(r['le'])} | {r['rival']}")
print('  n/m = sources it reaches before anyone else / travel cost to the nearest source')
for n, l in (('A', A), ('B', B)):
    print(n, 'cities', sum(rows[c]['cities'] for c in l), 'land', sum(rows[c]['land'] for c in l), {k: sum(rows[c]['own'][k] for c in l) for k in KEYS})
