"""Draws eastern North America as Civ 6 tiles and writes Maps/AtlanticAmerica.lua.
All geography here is our own, from approximate longitude/latitude points."""
import os, random, heapq, math, sys
random.seed(1911)
W, H = 45, 98          # new columns west of the Europe map
SNOW, TUNDRA, GRASS, PLAINS, DESERT, COAST, OCEAN = 12, 9, 0, 3, 6, 15, 16
FOREST, MARSH, ICE, NONE = 3, 5, 1, -1
def X(lon): return 1.2*(lon+92) if lon < -67 else 30+0.8*(lon+67)
def Y(lat): return 8+1.95*(lat-25)
def pt(lon, lat): return X(lon), Y(lat)
def center(x, y): return x+(0.5 if y % 2 else 0), y
def inside(px, py, poly):
    r = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:]+poly[:1]):
        if (y1 > py) != (y2 > py) and px < (x2-x1)*(py-y1)/(y2-y1)+x1: r = not r
    return r
P = lambda *c: [pt(*p) for p in c]
mainland = P((-99,29.6),(-91.5,29.4),(-90.2,28.9),(-89.2,28.9),(-89.4,30.2),(-88,30.3),(-86.5,30.4),(-85.3,29.7),(-84,30.1),(-83.1,29.1),
 (-82.8,27.8),(-81.9,26.2),(-81.3,25.1),(-80.0,25.2),(-79.9,26.8),(-80.5,28.4),(-81.2,29.9),(-81.2,31),(-80.6,32.1),(-79.1,33.1),(-77.8,33.9),(-76.4,34.7),(-75.3,35.3),(-75.8,36.9),
 (-75.0,38.4),(-74.8,39.2),(-74.0,39.8),(-73.7,40.7),(-72,41.2),(-69.7,41.5),(-70.4,42.6),(-70.0,43.6),(-68.3,44.2),(-67,44.7),(-65.6,45.2),(-64.9,45.4),(-66.1,44.3),(-65.5,43.4),(-63.5,44.5),
 (-61,45.2),(-59.7,46.1),(-60.6,47.0),(-61.6,45.9),(-64,46.1),(-64.9,47),(-64.6,47.9),(-66.3,48.0),(-64.0,48.7),(-65,49.3),(-67.5,48.9),(-69.3,48.1),(-70.6,47.0),(-69.8,48.3),(-68,49.4),
 (-66.3,50.3),(-62,50.4),(-59,50.9),(-57.2,51.6),(-55.7,52.4),(-56,53.6),(-58,54.9),(-60.5,55.8),(-62,57.5),(-64.2,60.4),(-65.2,59.4),(-66.2,58.8),(-68.3,58.6),(-69.8,59.6),(-70,61),(-73,62.2),
 (-77.5,62.5),(-78,60.5),(-77,57.8),(-76.6,56.4),(-78.7,55),(-79.0,53),(-78.8,51.4),(-80.5,51.2),(-82.2,53),(-82.4,55.1),(-85,55.5),(-88,56.8),(-92.5,57.4),(-94.5,59),(-94,61),(-91,63),(-88,64.2),(-86,66),(-86,71),(-99,71))
islands = [P((-59.4,47.6),(-55.8,46.9),(-53.4,46.6),(-52.5,47.6),(-53.3,48.8),(-55.3,49.9),(-55.4,51.6),(-57,51.0),(-58.5,49)),   # Newfoundland
 P((-85,21.8),(-82.5,23.3),(-80,23.1),(-77,21.9),(-74,20.3),(-74,19.5),(-85,19.5)),                                          # Cuba
 P((-78,64.4),(-72,62.9),(-65,61.8),(-63.5,65),(-67,69),(-72,71),(-83,71),(-80,66)),                                           # Baffin
 P((-86,63.5),(-81,63.2),(-81.5,65),(-85,65.5)),                                                                              # Southampton
 P((-64.4,46.0),(-62,46.0),(-62,46.7),(-64.4,47.0)),                                                                          # Prince Edward
 [(27.0,90.5),(30.5,86.2),(33.5,85.2),(36.5,88.2),(39.5,92),(41.5,97),(41.8,99),(26,99),(25.8,94)]]                            # Greenland's tip, moved to fit
lakes = [P((-92,46.4),(-89,48.4),(-86.4,48.9),(-84.6,47.2),(-84.8,46.4),(-87.5,46.5),(-89,46.8)), P((-88,41.6),(-86.3,41.7),(-85.9,43.9),(-85.2,45.6),(-87.2,45.4),(-88,43.5)),
 P((-84.2,46.1),(-80.6,46.0),(-79.9,44.6),(-81.5,43.2),(-82.6,43.0),(-83.2,44.3)), P((-83.4,41.4),(-81,42.6),(-78.8,43.0),(-80,42.0),(-82.2,41.2)),
 P((-79.9,43.7),(-76.3,44.3),(-76.3,43.4),(-79.4,43.3)), P((-76.7,37.0),(-76.6,39.3),(-75.8,39.3),(-75.9,37.0))]   # last: Chesapeake
# North-west Africa's coast (the Europe map cuts it off at its edge), the Azores and Bermuda
africa = {(x, y) for y in range(14) for x in range(W-(4 if y < 4 else 3 if y < 8 else 2 if y < 12 else 1), W)}; azores = {(41,29),(42,30)}; bermuda = {(32,22)}
bahamas = [(-78.2,24.6),(-77.0,26.4),(-75.2,24.0)]
T = {}
for x in range(W):
    for y in range(H):
        c = center(x, y); T[x, y] = OCEAN
        if any(inside(*c, p) for p in [mainland]+islands): T[x, y] = GRASS
        if any(inside(*c, p) for p in lakes): T[x, y] = COAST
for b in bahamas: T[round(pt(*b)[0]), round(pt(*b)[1])] = GRASS
for p in africa: T[p] = DESERT
for p in azores | bermuda: T[p] = GRASS
def nb(x, y):
    o = y % 2
    return {'E':(x+1,y),'W':(x-1,y),'NE':(x+o,y+1),'NW':(x-1+o,y+1),'SE':(x+o,y-1),'SW':(x-1+o,y-1)}
land = lambda p: T.get(p, OCEAN) < COAST
lakeset = {p for p, t in T.items() if t == COAST}
# single-tile pinholes between lakes are fine; shallow water within two tiles of land, all of Hudson Bay and the Gulf of St Lawrence
near = {p for p in T if land(p)}; ring = set(near)
for _ in range(2): ring |= {q for p in ring for q in nb(*p).values() if q in T}
for p in ring:
    if T[p] == OCEAN: T[p] = COAST
for (x, y) in list(T):
    lon = x/1.2-92 if x < 30 else (x-30)/0.8-67; lat = (y-8)/1.95+25
    if T[x, y] == OCEAN and ((lon < -76 and lat > 50) or (lon < -58 and 46 < lat < 51)): T[x, y] = COAST
# climate, hills, mountains
def dseg(p, line):
    b = 1e9
    for (x1, y1), (x2, y2) in zip(line, line[1:]):
        dx, dy = x2-x1, (y2-y1); t = max(0, min(1, ((p[0]-x1)*dx+(p[1]-y1)*dy)/(dx*dx+dy*dy))); b = min(b, math.hypot(p[0]-x1-t*dx, (p[1]-y1-t*dy)*.87))
    return b
appal = P((-85.2,34.2),(-83.6,35.5),(-81.6,37),(-79.6,38.8),(-78,40.6),(-75.6,41.8),(-74.2,42.4)); north = [P((-74.6,43.7),(-73.9,44.6)), P((-72.2,43.6),(-70.8,44.7),(-69,46)), P((-65.6,58),(-64,59.6)), P((-58.2,48.3),(-57,50.3)), P((-71,47.8),(-69,49.5))]
ozark = P((-93,35),(-91.5,37)); F = {}; C = {}
for (x, y), t in T.items():
    F[x, y] = NONE; C[x, y] = '-1'
    if t >= COAST: continue
    c = center(x, y); lon = c[0]/1.2-92 if c[0] < 30 else (c[0]-30)/0.8-67; lat = (y-8)/1.95+25; r = random.random(); green = y >= 85 and x >= 25
    if (x, y) in africa or (x, y) in azores: C[x, y] = 'a' if (x, y) in africa else 'e'; T[x, y] += r < .2; continue
    C[x, y] = 'CONTINENT_NORTH_AMERICA'
    if green: base = SNOW if y > 87 and 28 < x < 39 else TUNDRA
    elif lat > 63.5: base = SNOW
    elif lat > 59.5: base = SNOW if r < .45 else TUNDRA
    elif lat > 53: base = TUNDRA
    elif lat > 50.5: base = TUNDRA if r < .4 else GRASS
    elif lon < -86 and 38 < lat < 46: base = PLAINS if r < .65 else GRASS
    elif lat < 35 and lon < -83: base = PLAINS if r < .4 else GRASS
    elif lat < 24: base = PLAINS if r < .3 else GRASS
    else: base = PLAINS if r < .15 else GRASS
    r = random.random(); dA = dseg(c, appal); dN = min(dseg(c, l) for l in north); relief = 0
    if dA < .8: relief = 2 if r < .62 else 1
    elif dA < 2.6: relief = 1 if r < .7 else 0
    elif dN < .8: relief = 2 if r < .5 else 1
    elif dN < 2.4: relief = 1 if r < .55 else 0
    elif dseg(c, ozark) < 1.8: relief = 1 if r < .6 else 0
    elif green: relief = 2 if r < .15 else 1 if r < .45 else 0
    elif lat > 47: relief = 1 if r < .22 else 0
    elif lat > 31 and dA < 5: relief = 1 if r < .2 else 0
    if any(q in lakeset for q in nb(x, y).values()): relief = min(relief, 1)
    T[x, y] = base+relief
    if relief == 2 or base == SNOW or green: continue
    r = random.random()
    d = .75 if 45 < lat < 55 else .6 if dA < 3 or dN < 3 or lat > 42 and lon > -76 else .3 if 55 <= lat < 58 else .42 if lon > -88 else .25
    if lat >= 58: d = 0
    if r < d: F[x, y] = FOREST
    if relief == 0 and ((25 < lat < 27 and lon > -82.5) or (lat < 30.6 and -92 < lon < -89) or (51 < lat < 55 and -86 < lon < -78)) and base in (GRASS,) and random.random() < .55: F[x, y] = MARSH
# starting areas: flat, clear land on the exact tile, no mountains beside it
starts = {'WASHINGTON':(-77.3,39.0),'MONTGOMERY':(-86.3,32.4),'OTTAWA':(-75.7,45.4),'HAVANA':(-82.0,22.6),'LABRADOR':(-60.3,53.3),'CREE':(-76.5,52.0)}
S = {}
for n, ll in starts.items():
    px, py = pt(*ll); S[n] = min((p for p in T if land(p)), key=lambda p: math.hypot(center(*p)[0]-px, (p[1]-py)*.87))
S['GREENLAND'] = min((p for p in T if land(p) and p[1] >= 85 and p[0] > 25), key=lambda p: math.hypot(p[0]-28, p[1]-91))
for n, p in S.items():
    T[p] = T[p]//3*3 if n != 'GREENLAND' else TUNDRA; F[p] = NONE
    for q in nb(*p).values():
        if land(q) and T[q] % 3 == 2: T[q] -= 1
# polar ice on the top rows, away from coasts people sail along
for (x, y), t in T.items():
    if t >= COAST and y >= 95 and random.random() < (.35 if y == 95 else .7) and x < 26: F[x, y] = ICE
# rivers: walk along tile edges from source to mouth. Vertices use a doubled grid.
def verts(x, y): cx, cy = 2*x+(y % 2), 3*y; return dict(T=(cx,cy+2),UR=(cx+1,cy+1),LR=(cx+1,cy-1),B=(cx,cy-2),LL=(cx-1,cy-1))
edges = {}; adj = {}; touch = {}
for (x, y) in T:
    v = verts(x, y); n = nb(x, y)
    for d, a, b in (('E','UR','LR'),('SE','LR','B'),('SW','B','LL')):
        if n[d] in T: edges[frozenset((v[a], v[b]))] = ((x, y), d, n[d])
    for k in ((0,2),(1,1),(1,-1),(0,-2),(-1,-1),(-1,1)): touch.setdefault((2*x+(y % 2)+k[0], 3*y+k[1]), []).append((x, y))
for e, (p, d, q) in edges.items():
    if land(p) and land(q) and not (T[p] % 3 == 2 and T[q] % 3 == 2):
        a, b = e; adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
wet = lambda v: any(not land(p) for p in touch[v])
R = {p: [[0,-1],[0,-1],[0,-1]] for p in T}; used = set(); usedv = set()
FLOW = {'E':(1,lambda dx,dy: 0 if dy > 0 else 3),'SE':(2,lambda dx,dy: 1 if dy > 0 else 4),'SW':(0,lambda dx,dy: 5 if dy > 0 else 2)}
rivers = {'Mississippi':[(-91.2,44.5),(-90.5,41.5),(-90.4,38.7),(-89.5,36.5),(-90.8,33.5),(-91.2,31),(-90.0,29.3)],
 'Ohio':[(-80.2,40.6),(-82,38.6),(-85.5,38.2),(-88,37.8),(-89.6,37.0)], 'Tennessee':[(-84,36),(-86.3,34.7),(-88,35.5),(-88.6,37.2)],
 'St Lawrence':[(-76.0,44.6),(-73.6,45.6),(-71.3,46.8),(-70.0,47.6)], 'Ottawa':[(-79,47),(-77,45.9),(-74.3,45.4)], 'Hudson':[(-73.8,43.4),(-73.7,42),(-74.0,40.8)],
 'Connecticut':[(-71.6,44.6),(-72.4,42.8),(-72.4,41.3)], 'Susquehanna':[(-76,42),(-76.8,40.6),(-76.3,39.5)], 'Potomac':[(-79,39.3),(-77.6,39.2),(-76.8,38.2)], 'James':[(-79.3,37.6),(-77.5,37.4),(-76.4,37.0)],
 'Savannah':[(-83,34.8),(-81.9,33.4),(-81,32.1)], 'Alabama':[(-86.8,33.4),(-86.6,32.2),(-87.9,30.6)], 'Moose':[(-83,49.3),(-81.5,50.5),(-80.7,51.2)], 'Churchill':[(-65,54),(-62,53.4),(-60,53.6),(-57.5,54.2)], 'Penobscot':[(-69,46.2),(-68.6,45),(-68.7,44.4)]}
report = []
for name, way in rivers.items():
    line = [(2*pt(*p)[0], 3*pt(*p)[1]) for p in way]
    near = lambda v: dseg((v[0]/2, v[1]/3), [(a/2, b/3) for a, b in line])
    src = min((v for v in adj if not wet(v) and v not in usedv), key=lambda v: math.hypot((v[0]-line[0][0])/2, (v[1]-line[0][1])/3)); end = line[-1]; joins = name in ('Ohio','Tennessee','Ottawa')
    best = {src: 0}; prev = {}; q = [(0, src)]; goal = None
    while q:
        c, v = heapq.heappop(q)
        if c > best[v]: continue
        de = math.hypot((v[0]-end[0])/2, (v[1]-end[1])/3)
        if v != src and ((wet(v) and de < 4) or (joins and v in usedv)): goal = v; break
        if v != src and (v in usedv or wet(v)): continue
        for u in adj[v]:
            nc = c+1+2.5*near(u)
            if nc < best.get(u, 1e9): best[u] = nc; prev[u] = v; heapq.heappush(q, (nc, u))
    if goal is None: report.append(f'{name}: NOT PLACED'); continue
    path = [goal]
    while path[-1] != src: path.append(prev[path[-1]])
    path.reverse(); usedv.update(path)
    for a, b in zip(path, path[1:]):
        p, d, _ = edges[frozenset((a, b))]; i, f = FLOW[d]; R[p][i] = [1, f(b[0]-a[0], b[1]-a[1])]
    report.append(f'{name}: {len(path)-1} edges')
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, '..', 'ReliveAtlantic', 'Maps', 'AtlanticAmerica.lua'), 'w', newline='\n') as f:
    f.write('-- Generated by tools/make_america.py. Eastern North America for the Relive Atlantic map.\n'
            '-- Each tile: terrain feature continent, then flow (or -) for river NE, W and NW edges. One string per column, south to north.\n'
            f'ATLANTIC_AMERICA_WIDTH = {W}\nATLANTIC_AMERICA = {{\n')
    code = {'-1':'x','CONTINENT_NORTH_AMERICA':'n','a':'a','e':'e'}
    for x in range(W): f.write(f'[{x}]="'+';'.join(f"{T[x,y]},{F[x,y]},{code[C[x,y]]},"+''.join('-' if not r[0] else str(r[1]) for r in R[x,y]) for y in range(H))+'",\n')
    f.write('}\n')
print('land tiles', sum(t < COAST for t in T.values()), 'of', W*H); print('; '.join(report)); print('starts', S)
print('forest', sum(v == FOREST for v in F.values()), 'mountains', sum(t < COAST and t % 3 == 2 for t in T.values()))
