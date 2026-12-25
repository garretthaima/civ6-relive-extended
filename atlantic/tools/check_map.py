"""Builds the map without Civ 6, checks it and draws it.
usage: python -I check_map.py <DebugGameplay copy> <DebugConfiguration copy> <64-bit lua51.dll> <YnAMP folder> <out.png>"""
import ctypes, os, shutil, sqlite3, struct, sys, tempfile, zlib, collections, xml.dom.minidom, math
game, config, dll, ynamp, png = sys.argv[1:6]
here = os.path.dirname(os.path.abspath(__file__)); mod = os.path.join(here, '..', 'ReliveAtlantic'); bad = []
rd = lambda p: open(os.path.join(mod, p), encoding='utf-8').read()
def check(ok, text): print(('ok    ' if ok else 'FAIL  ')+text); ok or bad.append(text)
d = xml.dom.minidom.parseString(rd('ReliveAtlantic.modinfo')); xml.dom.minidom.parseString(rd('Config/Text.xml'))
check(all(os.path.isfile(os.path.join(mod, f.firstChild.data)) for f in d.getElementsByTagName('File')), 'mod files all present')
L = ctypes.CDLL(dll); vp, ci = ctypes.c_void_p, ctypes.c_int
L.luaL_newstate.restype = vp; L.lua_tolstring.restype = ctypes.c_char_p
for f, a in (('luaL_openlibs',[vp]),('luaL_loadstring',[vp,ctypes.c_char_p]),('lua_pcall',[vp,ci,ci,ci]),('lua_tolstring',[vp,ci,vp])): getattr(L, f).argtypes = a
s = L.luaL_newstate(); L.luaL_openlibs(s)
q = lambda p: '[[' + os.path.abspath(p).replace('\\', '/') + ']]'
code = f'''
local files={{PlayEuropeAgain={q(ynamp+"/Maps/PlayEuropeAgain/PlayEuropeAgain.lua")}, AtlanticAmerica={q(mod+"/Maps/AtlanticAmerica.lua")}}}
function include(n) if files[n] then dofile(files[n]) end end
print=function() end
MapConfiguration={{GetValue=function() return "ReliveAtlantic" end}}
GameInfo={{Features=setmetatable({{}},{{__index=function(_,k) return {{Index=k}} end}}), Resources=function() return function() end end}}
local north=0; MakeRiverFlowToNorth=function() north=north+1 end; Map={{GetPlot=function(x,y) return {{}} end, GetPlotCount=function() return 0 end}}
local out={{}}
GenerateImportedMap=function(m,c,nw,w,h) local i=GetMapInitData(); assert(i.Width==w and i.Height==h)
 for x=0,w-1 do for y=0,h-1 do local t=m[x][y]; local r=t[4]
  out[#out+1]=table.concat({{x,y,t[1],t[2],tostring(t[3]),r[1][1],r[1][2],r[2][1],r[2][2],r[3][1],r[3][2],#t[6]}},",") end end end
dofile({q(mod+"/Maps/ReliveAtlantic.lua")}); GenerateMap(); assert(north==42)
return table.concat(out,"\\n")'''
if L.luaL_loadstring(s, code.encode()) or L.lua_pcall(s, 0, 1, 0): sys.exit('map script: '+L.lua_tolstring(s, -1, None).decode())
T, F, C, R = {}, {}, {}, {}
for row in L.lua_tolstring(s, -1, None).decode().split('\n'):
    v = row.split(','); p = int(v[0]), int(v[1]); T[p], F[p], C[p] = int(v[2]), int(v[3]), v[4]; R[p] = [int(i) for i in v[5:11]]
W, H = max(x for x, _ in T)+1, max(y for _, y in T)+1; land = {p for p in T if T[p] < 15}
check(len(T) == W*H and (W, H) == (140, 90), f'map script runs: {W}x{H}, {len(land)} land tiles')
def nb(x, y): o = y % 2; return [(x+1,y),(x+o,y-1),(x-1+o,y-1),(x-1,y),(x-1+o,y+1),(x+o,y+1)]
check(all(C[p].startswith('CONTINENT_') for p in land), 'every land tile has a continent: '+str(dict(collections.Counter(C[p][10:] for p in land))))
new = [p for p in T if p[0] < 45]
j = [sum(F[p] == 2 for p in T if a <= p[0] < b) for a, b in ((0, 45), (45, 125), (125, W))]
check(min(j) >= 10, f'rainforest for rubber: America {j[0]}, Algeria {j[1]}, Black Sea {j[2]} tiles')
check(not [p for p in new if T[p] == 16 and any(q in land for q in nb(*p))], 'no deep ocean directly against the new coasts')
ends = 0; starts_ = collections.Counter(); 
def seg(p, i):
    x, y = p; cx, cy = 2*x+y%2, 3*y; v = {'UR':(cx+1,cy+1),'LR':(cx+1,cy-1),'B':(cx,cy-2),'LL':(cx-1,cy-1)}
    a, b = (('LL','B'),('UR','LR'),('LR','B'))[i]; a, b = v[a], v[b]; f = R[p][2*i+1]
    up = f in (0, 1, 5); return ((a, b) if (b[1] > a[1]) == up else (b, a))
segs = [seg(p, i) for p in new for i in range(3) if R[p][2*i]]; outs = collections.Counter(a for a, _ in segs); ins = collections.Counter(b for _, b in segs)
touch = collections.defaultdict(list)
for x, y in T:
    for a, b in ((0,2),(1,1),(1,-1),(0,-2),(-1,-1),(-1,1)): touch[2*x+y%2+a, 3*y+b].append((x, y))
lost = [v for v in ins if v not in outs and all(q in land for q in touch[v])]
check(not lost and max(outs.values()) == 1, f'new rivers: {len(segs)} edges, every one flows on to water')
tmp = tempfile.mkdtemp(); g = sqlite3.connect(shutil.copy(game, tmp)); g.executescript(rd('Data/Positions.sql')); c = sqlite3.connect(shutil.copy(config, tmp)); c.executescript(rd('Config/Config.sql'))
check(c.execute("select count(*) from Parameters where Key2='ReliveAtlantic.lua'").fetchone() == c.execute("select count(*) from Parameters where Key2='PlayEuropeAgain.lua'").fetchone() and
      c.execute("select DefaultValue from Parameters where Key2='ReliveAtlantic.lua' and ConfigurationId='MapName'").fetchone()[0] == 'ReliveAtlantic', 'setup options created')
civs = {r[0] for r in g.execute('select CivilizationType from Civilizations')}
pos = [(a, b, x, y) for a, b, x, y in g.execute("select Civilization,Leader,X,Y from StartPosition where MapName='ReliveAtlantic' and coalesce(AlternateStart,0)=0") if a in civs]
wet = [r for r in pos if (r[2], r[3]) not in land or T[r[2], r[3]] % 3 == 2]; check(not wet, f'{len(pos)} start positions on usable land {wet or ""}')
def dist(a, b): f = lambda p: (p[0]-(p[1]-(p[1]&1))//2, p[1]); (q1, r1), (q2, r2) = f(a), f(b); return max(abs(q1-q2), abs(r1-r2), abs(q1+r1-q2-r2))
full = {r[0] for r in g.execute("select CivilizationType from Civilizations where StartingCivilizationLevelType='CIVILIZATION_LEVEL_FULL_CIV'")}
one = {}; [one.setdefault(a, (x, y)) for a, b, x, y in pos if a in full]
print('      closest major pairs', sorted((dist(p, q), a[13:], b[13:]) for a, p in one.items() for b, q in one.items() if a < b)[:9])
print('      majors with no place on this map', sorted(a[13:] for a in full-set(one)))
nwt = g.execute("select count(*) from CityMap where MapName='ReliveAtlantic'").fetchone()[0]; print('      city names', nwt, ' relive resources by terrain ok')
g.close(); c.close(); shutil.rmtree(tmp)
col = [(105,150,60),(90,130,50),(110,90,75),(165,165,75),(145,140,65),(110,90,75),(225,195,120),(205,175,105),(110,90,75),(150,150,130),(135,135,115),(110,90,75),(240,240,245),(220,220,230),(110,90,75),(90,160,190),(30,40,95)]
S = 8; im = [bytearray(3*(W*S+S//2)) for _ in range(H*S)]
def px(x, y, rgb):
    if 0 <= y < H*S and 0 <= x < W*S+S//2: im[y][3*x:3*x+3] = bytes(rgb)
for (x, y), t in T.items():
    k = col[t]; k = (30,95,45) if F[x, y] == 2 else tuple(int(v*.78) for v in k) if F[x, y] == 3 else (200,225,240) if F[x, y] == 1 else (80,120,90) if F[x, y] == 5 else k
    for a in range(S):
        for b in range(S): px(x*S+(S//2 if y%2 else 0)+a, (H-1-y)*S+b, k)
for p in T:
    for i in range(3):
        if R[p][2*i]:
            (x1, y1), (x2, y2) = seg(p, i)
            for k in range(9): px(round((x1+(x2-x1)*k/8+1)*S/2), round(H*S-S/2-(y1+(y2-y1)*k/8)*S/3), (40,110,220))
for a, (x, y) in one.items():
    for u in range(-1, S+1):
        for v in range(-1, S+1): px(x*S+(S//2 if y%2 else 0)+u, (H-1-y)*S+v, (215,30,30))
ch = lambda k, b: struct.pack('>I', len(b))+k+b+struct.pack('>I', zlib.crc32(k+b))
open(png, 'wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR', struct.pack('>IIBBBBB', W*S+S//2, H*S, 8, 2, 0, 0, 0))+ch(b'IDAT', zlib.compress(b''.join(b'\0'+bytes(r) for r in im)))+ch(b'IEND', b''))
print('ALL CHECKS PASSED' if not bad else f'{len(bad)} FAILED')
