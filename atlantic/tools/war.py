"""Adds armies, navies and a war to simulate.py's land grabs, to compare countries and test bonuses ("leanings").
Unit strengths, costs, upkeep, iron and fuel are Relive's own; the war itself is a rough model. Compare runs, do not read them as forecasts.
usage: python -I war.py bank <map.json> <seconds> <seed> <bank.json> [leanings.json]   play land grabs once and keep them
       python -I war.py run <DebugGameplay copy> <bank.json> <ww1|ww2|any> <wars per land grab> [leanings.json|-] [results.json]
leanings.json: {"ENGLAND": {"ship_prod": .25, "iron": 1, "oil": 1}}. Keys: ship_prod, sub_prod, army_prod, tank_prod, prod (fractions, +.25 = 25% faster),
iron coal oil aluminum rubber (extra per turn), gold (per turn), home_cs army_cs ship_cs (combat strength), navy (added share of the budget for ships), free_ships (one per port).
settler and growth (fractions) work in the land grab, so give them to bank, not to run.
results.json: per country a list with one row per war it fought in: sea power, home sea %, people %, ahead (0-1), ships at the start of war, cities taken, lost.
A changed leaning reshuffles later luck: compare averages over 400+ wars from several banks. Under 5 points of 'own side ahead' is noise."""
import json, sys, random, math, sqlite3, collections, statistics as st, os
def world(path, *more):
    argv = sys.argv; sys.argv = ['simulate.py', path, '0', *more]; g = {'__name__': 'world'}
    exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'simulate.py'), encoding='utf-8').read(), 'simulate.py', 'exec'), g); sys.argv = argv
    return g
if sys.argv[1] == 'bank':
    import time
    w = world(sys.argv[2]); w['LEAN'].update(json.load(open(sys.argv[6])) if len(sys.argv) > 6 else {}); t0 = time.time(); games = []
    while time.time()-t0 < float(sys.argv[3]):
        log = w['play'](random.Random(int(sys.argv[4])*100000+len(games)))
        games.append({t: {n: [v[2]+4*v[0], v[1], v[5], [(q, w['res'][q]) for q in v[6]]] for n, v in m.items()} for t, m in log.items()})
    json.dump({'map': os.path.abspath(sys.argv[2]), 'games': games}, open(sys.argv[5], 'w')); print(len(games), 'land grabs'); sys.exit()
db = sqlite3.connect(f'file:{sys.argv[2]}?mode=ro', uri=True); bank = json.load(open(sys.argv[3])); MODE = sys.argv[4]; WARS = int(sys.argv[5])
LEAN = json.load(open(sys.argv[6])) if len(sys.argv) > 6 and sys.argv[6] != '-' else {}
KEYS = set('ship_prod sub_prod army_prod tank_prod prod iron coal oil aluminum rubber gold home_cs army_cs ship_cs navy free_ships'.split()); bad = [(n, k) for n in LEAN for k in LEAN[n] if k not in KEYS or n not in bank['games'][0]['50']]
if bad: sys.exit(f'unknown leaning: {bad}')
W = world(bank['map']); T, sea, disc, NB = W['T'], W['sea'], W['disc'], W['NB']
DIST = {}
def dist(a, b):
    if (a, b) not in DIST: DIST[a, b] = dist_(a, b)
    return DIST[a, b]
def dist_(a, b): f = lambda p: (p[0]-(p[1]-(p[1]&1))//2, p[1]); (q, r), (u, v) = f(a), f(b); return max(abs(q-u), abs(r-v), abs(q+r-u-v))
def zone(p):
    x, y = p
    if x >= 112 and 30 <= y <= 44: return 'BLACK'
    if 64 <= x <= 128 and y <= 40 and not (x < 72 and y > 36): return 'MED'
    return 'NORTH' if x >= 78 and y >= 50 else 'ATLANTIC'
ZONES = ['ATLANTIC', 'NORTH', 'MED', 'BLACK']
def coast(p, memo={}):
    if p not in memo: memo[p] = sorted({zone(q) for q in disc(p, 2) if q in sea})
    return memo[p]
body = {}
for p in T:
    if p in body or p in sea: continue
    todo = [p]; body[p] = p
    for q in todo:
        for r in NB[q]:
            if r not in sea and r not in body: body[r] = p; todo.append(r)
# --- units: standard ones, with each country's own version in place of the one it replaces
F = "u.UnitType,u.Domain,u.Cost,u.Combat,u.RangedCombat,u.Bombard,u.Range,u.BaseMoves,u.Maintenance,coalesce(u.PromotionClass,''),coalesce(t.Cost,(select case c.EraType when 'ERA_ANCIENT' then 150 when 'ERA_CLASSICAL' then 450 when 'ERA_MEDIEVAL' then 900 when 'ERA_RENAISSANCE' then 1100 when 'ERA_INDUSTRIAL' then 1500 when 'ERA_MODERN' then 2000 when 'ERA_ATOMIC' then 3000 else 5600 end from Civics c where c.CivicType=u.PrereqCivic),5),u.StrategicResource,coalesce(x.ResourceCost,0),coalesce(x.ResourceMaintenanceAmount,0),x.ResourceMaintenanceType"
Q = f"select {F} from Units u left join Technologies t on t.TechnologyType=u.PrereqTech left join Units_XP2 x on x.UnitType=u.UnitType where u.FormationClass in ('FORMATION_CLASS_LAND_COMBAT','FORMATION_CLASS_NAVAL') and u.Cost>=40 and u.MustPurchase=0 and "
class U:
    def __init__(s, r):
        s.name, s.dom, s.cost, cs, rcs, bomb, s.range, s.moves, s.upkeep, cl, s.tech, a, s.need, s.burn, b = r
        s.cl = cl[16:]; s.res = a and a[9:]; s.fuel = b and b[9:]; s.cs = cs
        s.att = max(cs, rcs, bomb-8 if s.dom == 'DOMAIN_SEA' else bomb-17)     # bombard is weaker against units
        s.worth = math.exp(.05*((s.att+cs)/2+(3 if s.range > 1 else 0)))/(s.cost+50*s.upkeep)
std = {r[0]: U(r) for r in db.execute(Q+"u.TraitType is null")}
def roster(n):
    own = [U(r) for r in db.execute(Q+"u.TraitType in (select TraitType from CivilizationTraits where CivilizationType=?)", ('CIVILIZATION_'+n,))]
    rep = dict(db.execute("select CivUniqueUnitType,ReplacesUnitType from UnitReplaces")); gone = {rep.get(u.name) for u in own}
    return [u for k, u in std.items() if k not in gone]+own
# What Relive already gives, as far as this model can use it. The museum adds 150% in one city, taken as a third of the country.
HAVE = {'ENGLAND': {'free_ships': 1}, 'RWW_AUSTRIA_HUNGARY': {'museum': .5}}
TECH = [(0, 200), (60, 300), (80, 450), (100, 550), (125, 1100), (150, 1500), (175, 1700), (200, 2000)]
RATE = {k[9:]: v for k, v in db.execute("select ResourceType,ImprovedExtractionRate from Resource_Consumption")}
SIDES = {'ww1': (['ENGLAND', 'FRANCE', 'RUSSIA', 'ROME', 'CANADA', 'AMERICA'], ['GERMANY', 'RWW_AUSTRIA_HUNGARY', 'OTTOMAN'], {'AMERICA': 30, 'ROME': 8}),
         'ww2': (['ENGLAND', 'FRANCE', 'CANADA', 'RWW_POLAND', 'NETHERLANDS', 'NORWAY', 'RWW_USSR', 'AMERICA'], ['GERMANY', 'ROME', 'HUNGARY'], {'AMERICA': 25, 'RWW_USSR': 15})}
START, END = 60, 190
ROST = {}; OLD = dict(db.execute("select u.UnitType,t.Cost from Units u join Technologies t on t.TechnologyType=u.MandatoryObsoleteTech"))
def power(us): return sum(math.exp(.04*((u[0].att+u[0].cs)/2+u[3]-(20 if u[2] else 0)))*u[1]/100 for u in us)
def fight(rng, A, B, bonus, rate):
    """Both lists shoot once at random targets with Civ 6's damage formula. bonus = extra strength for (A, B)."""
    hits = []
    for us, them, b, tb in ((A, B, bonus[0], bonus[1]), (B, A, bonus[1], bonus[0])):
        if not them: continue
        for u in us:
            if rng.random() < rate:
                v = rng.choice(them); mod = lambda w: -(100-w[1])/10-(20 if w[2] else 0)+w[3]
                d = u[0].att+b+mod(u)-(v[0].cs+tb+mod(v)); hits.append((v, math.exp(.04*d)*rng.uniform(24, 36)))
                if u[0].range < 2: hits.append((u, math.exp(-.04*d)*rng.uniform(24, 36)))
    for v, h in hits: v[1] -= h
    for us in (A, B): us[:] = [u for u in us if u[1] > 0]
def war(game, rng):
    names = list(game['50']); L = {n: collections.defaultdict(float, HAVE.get(n, {})) for n in names}
    for n in names:
        for k, v in LEAN.get(n, {}).items(): L[n][k] += v
    if MODE == 'any':
        pick = rng.sample(names, min(8, len(names))); side = {n: i % 2 for i, n in enumerate(pick)}; late = {}
    else: a, b, late = SIDES[MODE]; side = {**{n: 0 for n in a if n in names}, **{n: 1 for n in b if n in names}}
    begin = rng.randint(95, 125); S = {}
    for n in names:
        c = [(tuple(p), pop) for p, pop in game['150'][n][2]]; tot = sum(v for _, v in c)
        S[n] = dict(cities=dict(c), pop=tot, land=[], ships=[], bank=[0., 0.], stock=collections.Counter(), capital=c[0][0], hold=[(tuple(q), k) for q, k in game['150'][n][3]], built=0, taken=0, lost=0, dry=0, seen=0,
                    gold=0., gift=0, early={tuple(p) for p, _ in game['100'][n][2]}, taste=rng.uniform(.85, 1.15), n0=len(c))
        if n not in ROST: ROST[n] = roster(n)
    home = lambda n: S[n]['capital']; sway = {z: .5 for z in ZONES}; share = []
    owner = {p: n for n in names for p in S[n]['cities']}
    first = {n: dict(S[n]['cities']) for n in names}; touch = {}; moved = 0
    near = {n: any(body[home(m)] == body[home(n)] and dist(home(m), home(n)) < 25 for m in names if m != n) for n in names}
    for t in range(START, END+1):
        lim = [v for k, v in TECH if k <= t][-1]; f = min(1, (t-50)/100)
        fighting = [n for n in side if t >= begin+late.get(n, 0) and S[n]['cities']]
        foe = lambda n: [m for m in fighting if side[m] != side[n]] if n in fighting else []
        front = collections.defaultdict(list)                       # land neighbours at war
        for n in fighting:
            for m in foe(n):
                k = (min(n, m), max(n, m), moved)
                if k not in touch: touch[k] = any(body[p] == body[q] and dist(p, q) <= 13 for p in S[n]['cities'] for q in S[m]['cities'])
                if touch[k]: front[n].append(m)
        for n in names:
            s, l = S[n], L[n]
            if not s['cities']: continue
            g = [game[k][n] for k in ('50', '100', '150')]; base = g[0][0]+(g[1][0]-g[0][0])*min(1, 2*f) if f < .5 else g[1][0]+(g[2][0]-g[1][0])*(2*f-1)
            left = sum(first[n].get(p, 0) for p in s['cities'])/max(1, s['pop']); won = sum(v for p, v in s['cities'].items() if p not in first[n])
            prod = base*left*s['taste']+won*.6*base/max(1, s['pop'])
            ctl = lambda z: 1. if n not in fighting else sway[z] if side[n] == 0 else 1-sway[z]
            ports = [p for p in s['cities'] if coast(p)]; wet = collections.Counter(z for p in ports for z in coast(p))
            hz = max(wet, key=wet.get) if wet else None
            if hz and n in fighting: prod *= 1-.25*len(ports)/len(s['cities'])*max(0, .5-sum(ctl(z)*k for z, k in wet.items())/sum(wet.values()))*2    # blockade
            for q, k in s['hold']:
                if rng.random() > min(1, .25+f*.75)*.9 or k not in RATE: continue
                if (body.get(q) != body[home(n)] or dist(q, home(n)) > 35) and hz and rng.random() > min(1, 2*ctl(hz)): continue      # cut off
                s['stock'][k] += RATE[k]
            for k in ('iron', 'coal', 'oil', 'aluminum', 'rubber'): s['stock'][k.upper()] += l[k]
            for k in s['stock']: s['stock'][k] = min(s['stock'][k], 60)
            for us in (s['land'], s['ships']):
                for u in us:
                    if u[0].burn and u[0].fuel: ok = s['stock'][u[0].fuel] >= u[0].burn; s['stock'][u[0].fuel] -= u[0].burn if ok else 0; u[2] = not ok
                    if us is s['ships'] and u[0].burn: s['dry'] += u[2]; s['seen'] += 1
                    u[1] = min(100, u[1]+(12 if us is s['ships'] else 7))
            gold = 4+2.5*len(s['cities'])+.5*sum(s['cities'].values())+l['gold']; keep = sum(u[0].upkeep for u in s['land']+s['ships'])
            navy = 0 if not ports else min(.8, (.2 if front[n] or (n not in fighting and near[n]) else .6)*(.5+.5*len(ports)/len(s['cities']))+l['navy'])
            mil = prod*(1+l['prod'])*(.6 if n in fighting else .3)
            s['bank'][0] += mil*(1-navy); s['bank'][1] += mil*navy; s['gold'] += .4*max(0, gold-keep)
            if s['gold'] >= 200: s['gold'] -= 200; s['bank'][rng.random() < navy] += 50          # buying costs 4 gold per production
            for i, dom, us in ((0, 'DOMAIN_LAND', s['land']), (1, 'DOMAIN_SEA', s['ships'])):
                if keep > gold+(12 if n in fighting else 0): s['bank'][i] = min(s['bank'][i], 700); continue
                can = [u for u in ROST[n] if u.dom == dom and lim*.2 <= u.tech <= lim and s['stock'][u.res] >= u.need or u.dom == dom and u.tech <= lim and not u.res and u.tech >= lim*.2]
                can = [u for u in can if OLD.get(u.name, 1e9) > lim]
                if i: can = [u for u in can if u.cl not in ('NAVAL_CARRIER', 'CORVETTE', 'TORPEDO_BOAT')]
                if not can: continue
                if s.get(('want', i)) not in can: s['want', i] = rng.choices(can, [(u.worth*1000)**2 for u in can])[0]
                u = s['want', i]; fast = 1+(l['ship_prod']+(l['sub_prod'] if u.cl == 'SUBMARINE' else 0) if i else l['army_prod']+(l['museum'] if lim >= 450 else 0)+(l['tank_prod'] if 'TANK' in u.cl or u.cl == 'MECH_INFANTRY' else 0))
                if i and s['gift'] < l['free_ships']*len(ports) and rng.random() < .05: s['gift'] += 1; us.append([max(can, key=lambda u: u.att), 100., False, l['ship_cs']])
                if s['bank'][i]*fast >= u.cost:
                    s['bank'][i] -= u.cost/fast; us.append([u, 100., False, l['ship_cs'] if i else l['army_cs']]); s['built'] += i; s['want', i] = None
                    if u.res: s['stock'][u.res] -= u.need
        if t == begin:
            S0 = {n: (len(S[n]['ships']), power(S[n]['ships'])) for n in names}
            for n in names: S[n]['built'] = S[n]['dry'] = S[n]['seen'] = 0
        if not fighting: continue
        # --- at sea: ships go where home ports and enemy ships are
        where = {z: ([], []) for z in ZONES}; back = {}
        fleet = {z: collections.Counter() for z in ZONES}
        for n in fighting:
            wet = collections.Counter(z for p in S[n]['cities'] for z in coast(p)); threat = collections.Counter(z for m in foe(n) for p in S[m]['cities'] for z in coast(p))
            w = [wet[z]/max(1, sum(wet.values()))+.7*threat[z]/max(1, sum(threat.values()))*(z in wet or z != 'BLACK') for z in ZONES]
            if sum(w) == 0: continue
            for u in S[n]['ships']: z = rng.choices(ZONES, w)[0]; where[z][side[n]].append(u); back[id(u)] = n
        for z in ZONES:
            A, B = where[z]; pa, pb = power(A), power(B); now = .5 if pa+pb == 0 else pa/(pa+pb); sway[z] += .25*(now-sway[z])
            if A and B: fight(rng, A, B, (0, 0), .22)
        for n in fighting: S[n]['ships'] = [u for u in S[n]['ships'] if u[1] > 0]
        # --- on land
        army = {}; done = set(); landing = set()
        for n in fighting:
            if front[n]:
                for u in S[n]['land']: army.setdefault((n, rng.choice(front[n])), []).append(u)
        for n in fighting:                                          # no land front: send troops to an ally's, if the sea is ours
            ports = {z for p in S[n]['cities'] for z in coast(p)}
            if not front[n] and ports:
                z = max(sorted(ports), key=lambda z: sway[z] if side[n] == 0 else 1-sway[z]); c = sway[z] if side[n] == 0 else 1-sway[z]
                go = [(m, k) for m in fighting if side[m] == side[n] for k in front[m]]
                if c > .5 and go: key = sorted(go)[rng.randrange(len(go))]; army.setdefault(key, []).extend(S[n]['land'][:8])
                elif c > .7 and foe(n):                             # landing on an enemy coast
                    m = rng.choice(foe(n)); port = [p for p in S[m]['cities'] if set(coast(p)) & ports]
                    if port: army.setdefault((n, m), []).extend(S[n]['land'][:8]); landing.add((n, m))
        for n, m in sorted(army):
            if (m, n) in done or (n, m) in done: continue
            done.add((n, m)); alive = lambda us: [u for u in us if u[1] > 0]; A = alive(army[n, m]); B = alive(army.get((m, n), [])) or alive(S[m]['land'])[:4]; pa, pb = power(A), power(B)
            wall = 5*math.exp(.04*(20+lim**.5)); a, b = (n, m) if pa > pb or (n, m) in landing else (m, n); hb = 5+L[b]['home_cs']
            fight(rng, A, B, (hb, 0) if a == m else (-10*((n, m) in landing), hb), .25)
            if not S[b]['cities'] or not S[a]['cities']: continue
            c = min(S[b]['cities'], key=lambda p: (not coast(p) if (n, m) in landing else 0, min(dist(p, q) for q in S[a]['cities'])))
            free = max([(sway[z] if side[a] == 0 else 1-sway[z]) for z in coast(c)] or [0])      # ships shell a coastal city if they hold the sea
            guns = max(0, free-.5)*power([u for u in S[a]['ships'] if u[0].range > 1][:6])
            pa, pb = power(A)+(guns if a == n else 0), power(B)+(guns if a == m else 0); hi, lo = max(pa, pb), min(pa, pb); r = hi/(lo+wall*math.exp(.04*L[b]['home_cs'])/2)
            if (a == n) == (pa > pb) and r > 1.3 and rng.random() < .07*(min(r, 4)-1):
                S[a]['cities'][c] = S[b]['cities'].pop(c); S[a]['taken'] += 1; S[b]['lost'] += 1; moved += 1
        for n in fighting: S[n]['land'] = [u for u in S[n]['land'] if u[1] > 0]
        share.append(dict(sway))
    out = {}
    for n in names:
        s = S[n]; z = collections.Counter(z for p in first[n] for z in coast(p)); hz = max(z, key=z.get) if z else None
        c = st.mean(x[hz] for x in share) if hz and share else .5
        out[n] = dict(ships0=S0[n][0], sea0=S0[n][1], built=s['built'], ships=len(s['ships']), sea=power(s['ships']), army=power(s['land']), dry=100*s['dry']/max(1, s['seen']),
                      control=100*(c if side.get(n) == 0 else 1-c) if n in side else None, taken=s['taken'], lost=s['lost'], pop=100*sum(s['cities'].values())/max(1, s['pop']), dead=100*(not s['cities']))
    tot = [sum(sum(S[n]['cities'].values()) for n in side if side[n] == i)/max(1, sum(S[n]['pop'] for n in side if side[n] == i)) for i in (0, 1)]
    return out, side, .5 if tot[0] == tot[1] else float(tot[0] > tot[1])
if __name__ == '__main__':
    R = []
    for i, g in enumerate(bank['games']):
        for k in range(WARS): R.append(war(g, random.Random(f"{os.path.basename(sys.argv[3])}/{i}/{k}")))
    if len(sys.argv) > 7:
        json.dump({n: [[r[0][n][k] for k in ('sea', 'control', 'pop')]+[r[2] if r[1][n] == 0 else 1-r[2]]+[r[0][n][k] for k in ('ships0', 'taken', 'lost')] for r in R if n in r[1]] for n in R[0][0]}, open(sys.argv[7], 'w'))
    print(MODE, len(R), 'wars, leanings', json.dumps(LEAN)); names = list(R[0][0])
    if MODE != 'any': print(f"first side comes out ahead in {100*sum(r[2] for r in R)/len(R):.0f}%")
    print('                   at start of war |  over the war                                   at the end\n                   ships  sea power | built  no fuel%  home sea%  taken  lost | ships sea power army  people%  knocked out%  own side ahead%')
    for n in sorted(names, key=lambda n: -st.mean(r[0][n]['sea0'] for r in R)):
        m = lambda k: st.mean([r[0][n][k] for r in R if n in r[1] and r[0][n][k] is not None] or [0]); w = [r[2] if r[1][n] == 0 else 1-r[2] for r in R if n in r[1]]
        a = lambda k: st.mean(r[0][n][k] for r in R)
        print(f"{n[:18]:18} {a('ships0'):5.1f} {a('sea0'):8.0f}   | {m('built'):5.1f} {m('dry'):7.0f} {m('control'):9.0f} {m('taken'):8.1f} {m('lost'):5.1f} | {m('ships'):5.1f} {m('sea'):7.0f} {m('army'):6.0f} {m('pop'):7.0f} {m('dead'):9.0f}" + (f" {100*st.mean(w):12.0f}" if w else '      neutral'))
