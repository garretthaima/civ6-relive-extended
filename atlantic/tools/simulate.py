"""Plays the opening land grab many times: settling, growth, borders and resource colonies, no war.
Simplified rules, so compare countries with each other rather than reading the numbers as a forecast.
usage: python -I simulate.py <map.json> <seconds> [seed] [buildings=1]"""
import json, sys, heapq, random, time, collections, statistics as st
d = json.load(open(sys.argv[1])); LIMIT = float(sys.argv[2]); seed0 = int(sys.argv[3]) if len(sys.argv) > 3 else 1
T = {(x, y): t for x, y, t, f, r in d['T']}; F = {(x, y): f for x, y, t, f, r in d['T']}
def near6(p): x, y = p; o = y % 2; return ((x+1,y),(x+o,y-1),(x-1+o,y-1),(x-1,y),(x-1+o,y+1),(x+o,y+1))
NB = {p: [q for q in near6(p) if q in T] for p in T}
fresh, river = set(), set()
for x, y, t, f, r in d['T']:
    for i, q in enumerate(((x-1+y%2,y-1), (x+1,y), (x+y%2,y-1))):
        if r[2*i]: fresh.add((x, y)); fresh.add(q); river.add(((x, y), q)); river.add((q, (x, y)))
sea = {p for p in T if T[p] >= 15}; peak = {p for p in T if T[p] < 15 and T[p] % 3 == 2}; ice = {p for p in T if F[p] == 1}
FOOD = {0:2,1:2,3:1,4:1,9:1,10:1,15:1,16:1}; PROD = {1:1,3:1,4:2,10:1,13:1,7:1}
def fp(p):
    if p in peak or p in ice: return (0, 0)
    return FOOD.get(T[p],0)+{2:1,5:2}.get(F[p],0), PROD.get(T[p],0)+(F[p] == 3)
Y = {p: fp(p) for p in T}
# Relive's movement: desert and snow cost 2, hills +1, forest and rainforest +1, marsh +2, ocean 2, crossing a river or boarding a ship +3
def step(q): return (1 if T[q] == 15 else 2 if T[q] == 16 else (2 if T[q] in (6,7,12,13) else 1)+(T[q] % 3 == 1)+{2:1,3:1,5:2}.get(F[q],0))
ST = {p: step(p) for p in T}
def disc(p, n):
    seen = {p}; edge = [p]
    for _ in range(n): edge = [q for e in edge for q in NB[e] if q not in seen and not seen.add(q)]
    return seen
def memo(f):
    c = {}
    def g(*a):
        if a not in c: c[a] = f(*a)
        return c[a]
    return g
disc = memo(disc)
@memo
def reach(s, ships):
    best = {s: 0}; h = [(0, s)]; lim = 44 if ships else 30
    while h:
        c, p = heapq.heappop(h)
        if c > best[p]: continue
        for q in NB[p]:
            if q in peak or q in ice or (q in sea and not ships): continue
            k = c+ST[q]+(3 if (q in sea) != (p in sea) else 0)+(3 if (p, q) in river else 0)
            if k <= lim and k < best.get(q, 1e9): best[q] = k; heapq.heappush(h, (k, q))
    return best
res = {(int(x), int(y)): k[9:] for x, y, k in d['res']}
WANT = {'OIL':3,'IRON':3,'ALUMINUM':2,'COAL':1.5,'NITER':1.5,'CHROMIUM':1,'TUNGSTEN':1,'RUBBER':1,'HORSES':.7,'URANIUM':.5}
@memo
def worth(p):
    ys = sorted((Y[q][0]*1.1+Y[q][1] for q in disc(p, 2) if q != p), reverse=True)[:8]
    wet = 5 if p in fresh else 2.5 if any(q in sea for q in NB[p]) else 0
    return sum(ys)+wet+sum(1.5*WANT[res[q]] for q in disc(p, 3) if q in res)
@memo
def output(p, pop, rad):
    ys = sorted((Y[q] for q in disc(p, rad) if q != p), key=lambda v: v[0]*1.2+v[1], reverse=True)[:pop]
    return 2+sum(v[0] for v in ys), 1+sum(v[1] for v in ys)
sites = [p for p in T if p not in sea and p not in peak and p not in ice and worth(p) >= 20]; siteset = set(sites)
@memo
def options(s, ships): r = reach(s, ships); return [(p, r[p]) for p in r if p in siteset and p != s]
# Palace, buildings and districts, the same for everybody. 0 leaves only terrain.
BUILD = float(sys.argv[4]) if len(sys.argv) > 4 else 1
LEAN = {}                                   # country: {'settler': .25, 'growth': .1}, set by war.py
TURNS, MARKS = 150, (50, 100, 150)
def play(rng):
    own, blocked = {}, set(); C = {}
    def found(c, p, t):
        C[c].append([p, 1, 0., t, 1]); blocked.update(disc(p, 4))
        for q in disc(p, 1): own.setdefault(q, c)
    ships_at = rng.randint(15, 45); colonial = rng.randint(35, 60); refine = colonial+rng.randint(5, 30); spread = rng.uniform(.6, 1.2)
    P = {}
    for n, x, y, m in d['starts']: C[n] = []; found(n, (x, y), 0); 
    majors = [n for n, x, y, m in d['starts'] if m]
    for n, x, y, m in d['starts']:
        if not m:
            for q in disc((x, y), 2): own.setdefault(q, n)
    for n in majors: P[n] = dict(stock=0., made=0, trek=[], drive=rng.uniform(.35, .65), cap=rng.randint(10, 22), col=0., colonies=[], skill=rng.uniform(.85, 1.15))
    log = {}
    for t in range(1, TURNS+1):
        order = majors[:]; rng.shuffle(order); ships = t >= ships_at
        for n in order:
            pl = P[n]; mine = C[n]; prod = 0
            for c in mine:
                p, pop, food, born, rad = c; f, pr = output(p, pop, rad); prod += pr+BUILD*(min(4, .5+(t-born)/25)+(3 if c is mine[0] else 0)); f += BUILD*min(3, (t-born)/30)
                cap = (12 if p in fresh else 8)+(t//25)
                need = 15+8*(pop-1)+(pop-1)**1.5
                if pop < cap: c[2] += max(0, f-2*pop)*pl['skill']*(1+LEAN.get(n, {}).get('growth', 0))+.3
                if c[2] >= need: c[1] += 1; c[2] = 0
                age = t-born; r = 1+(age >= 14)+(age >= 45)
                if r > rad:
                    c[4] = r
                    for q in disc(p, r): own.setdefault(q, n)
            # settlers
            for tr in pl['trek'][:]:
                if tr[1] <= t:
                    pl['trek'].remove(tr)
                    if tr[0] not in blocked and own.get(tr[0], n) == n: found(n, tr[0], t)
                    else: pl['stock'] += (80+30*pl['made'])*.7      # beaten to it, tries again later
            pl['stock'] += prod*pl['drive']*pl['skill']; pl['col'] += prod*.08*pl['skill']
            cost = (80+30*pl['made'])/(1+LEAN.get(n, {}).get('settler', 0))
            if pl['stock'] >= cost and len(mine)+len(pl['trek']) < pl['cap']:
                target = {q for tr in pl['trek'] for q in disc(tr[0], 4)}; best = None
                for c in rng.sample(mine, min(3, len(mine))):
                    for p, k in options(c[0], ships):
                        if p in blocked or p in target or own.get(p, n) != n: continue
                        v = worth(p)-k*spread+rng.uniform(0, 4)
                        if best is None or v > best[0]: best = (v, p, k)
                if best and best[0] > 5: pl['trek'].append((best[1], t+1+best[2]//2)); pl['stock'] -= cost; pl['made'] += 1
                else: pl['stock'] = min(pl['stock'], cost)
            # resource colonies outside borders
            if t >= colonial and pl['col'] >= 60+15*len(pl['colonies']):
                have = collections.Counter(res[q] for q in res if own.get(q) == n); best = None
                for c in rng.sample(mine, min(4, len(mine))):
                    r = reach(c[0], ships)
                    for q, k in res.items():
                        if q in own or q not in r or (k == 'OIL' and t < refine): continue
                        v = WANT[k]*12/(1+have[k])-r[q]*.4+rng.uniform(0, 3)
                        if best is None or v > best[0]: best = (v, q)
                if best and best[0] > 0: own[best[1]] = n; pl['colonies'].append(best[1]); pl['col'] = 0
        if t in MARKS:
            log[t] = {n: (len(C[n]), sum(c[1] for c in C[n]), sum(output(c[0], c[1], c[4])[1] for c in C[n]), collections.Counter(res[q] for q in res if own.get(q) == n), len(P[n]['colonies']),
                [(c[0], c[1]) for c in C[n]], [q for q in res if own.get(q) == n]) for n in majors}
    return log
if __name__ == '__main__':
    out = []; t0 = time.time(); i = 0
    while time.time()-t0 < LIMIT: out.append(play(random.Random(seed0*100000+i))); i += 1
    print(sys.argv[1].split('/')[-1], len(out), 'games', f'{time.time()-t0:.0f}s')
    names = list(out[0][50]); KEYS = ['OIL','ALUMINUM','IRON','COAL','NITER','RUBBER','CHROMIUM','TUNGSTEN']
    print('turn 100 (10th-90th pct) and 150    cities100       cities150 prod100 prod150 colonies | average held at 150, and % of games with none')
    rank = lambda g, n: 1+sum(g[150][m][2] > g[150][n][2] for m in names)
    for n in sorted(names, key=lambda n: -st.mean(g[150][n][2] for g in out)):
        c = sorted(g[100][n][0] for g in out); e = sorted(g[150][n][0] for g in out); a = len(c)//10; mean = lambda t, j: st.mean(g[t][n][j] for g in out)
        print(f"{n[:18]:18} {mean(100,0):5.1f} ({c[a]}-{c[-1-a]})  {mean(150,0):5.1f} ({e[a]}-{e[-1-a]}) {mean(100,2):6.0f} {mean(150,2):6.0f} rank {st.mean(rank(g,n) for g in out):4.1f} {mean(150,4):4.1f} | "+' '.join(f"{k[:4]} {st.mean(g[150][n][3][k] for g in out):.1f}/{100*sum(g[150][n][3][k] == 0 for g in out)//len(out)}%" for k in KEYS))
