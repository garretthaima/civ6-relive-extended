"""Builds the map without Civ 6, checks it and draws it.
usage: python -I check_map.py <DebugGameplay copy> <DebugConfiguration copy> <64-bit lua51.dll> <YnAMP folder> <out.png>
With two more arguments, <CIV,CIV,...> <out.json>, only those countries play and the map is saved for balance.py instead."""
import ctypes, os, shutil, sqlite3, struct, sys, tempfile, zlib, collections, xml.dom.minidom, math
game, config, dll, ynamp, png = sys.argv[1:6]; lineup = sys.argv[6].split(',') if len(sys.argv) > 7 else None
here = os.path.dirname(os.path.abspath(__file__)); mod = os.path.abspath(os.path.join(here, '..', 'ReliveAtlantic')); bad = []
rd = lambda p: open(os.path.join(mod, p), encoding='utf-8').read()
def check(ok, text): print(('ok    ' if ok else 'FAIL  ')+text); ok or bad.append(text)
d = xml.dom.minidom.parseString(rd('ReliveAtlantic.modinfo')); xml.dom.minidom.parseString(rd('Config/Text.xml'))
check(all(os.path.isfile(os.path.join(mod, f.firstChild.data)) for f in d.getElementsByTagName('File')), 'mod files all present')
L = ctypes.CDLL(dll); vp, ci = ctypes.c_void_p, ctypes.c_int
L.luaL_newstate.restype = vp; L.lua_tolstring.restype = ctypes.c_char_p
for f, a in (('luaL_openlibs',[vp]),('luaL_loadstring',[vp,ctypes.c_char_p]),('lua_pcall',[vp,ci,ci,ci]),('lua_tolstring',[vp,ci,vp])): getattr(L, f).argtypes = a
s = L.luaL_newstate(); L.luaL_openlibs(s)
q = lambda p: '[[' + os.path.abspath(p).replace('\\', '/') + ']]'
tmp = tempfile.mkdtemp(); g = sqlite3.connect(shutil.copy(game, tmp)); g.executescript(rd('Data/Positions.sql')); c = sqlite3.connect(shutil.copy(config, tmp)); c.executescript(rd('Config/Config.sql'))
TI = {'GRASS':0,'PLAINS':3,'DESERT':6,'TUNDRA':9,'SNOW':12,'COAST':15,'OCEAN':16}; FI = {'JUNGLE':2,'FOREST':3,'MARSH':5,'ICE':1}
rules = {k: [] for k, in g.execute("select ResourceType from Resources")}
for k, t in g.execute("select ResourceType,TerrainType from Resource_ValidTerrains"):
    b = t[8:].replace('_HILLS','').replace('_MOUNTAIN','')
    if b in TI: rules[k].append(f'[{TI[b]+("HILLS" in t)}]=true')
for k, t in g.execute("select ResourceType,FeatureType from Resource_ValidFeatures"):
    if t[8:] in FI: rules[k].append(f'f{FI[t[8:]]}=true')
resources = '{'+','.join(f'{k}={{{",".join(v)}}}' for k, v in rules.items())+'}'
g.execute("delete from StartPosition where Leader is not null and Leader not in (select LeaderType from Leaders)")
# CityStates.sql leaves only these city-states in the game.
pool = [r[0] for r in c.execute("select Value from MapSupportedValues where Map='ReliveAtlantic.lua' and Domain='Expansion2CityStates'")]
g.execute(f"delete from StartPosition where Civilization in (select CivilizationType from Civilizations where StartingCivilizationLevelType<>'CIVILIZATION_LEVEL_FULL_CIV') and Civilization not in ({','.join('?'*len(pool))})", pool)
if lineup: g.execute(f"delete from StartPosition where Civilization in (select CivilizationType from Civilizations where StartingCivilizationLevelType='CIVILIZATION_LEVEL_FULL_CIV') and Civilization not in ({','.join('?'*len(lineup))})", ['CIVILIZATION_'+c for c in lineup])
Q = "select distinct s.X,s.Y from StartPosition s join Civilizations c on c.CivilizationType=s.Civilization where s.MapName='ReliveAtlantic' and coalesce(s.AlternateStart,0)=0 and c.StartingCivilizationLevelType %s 'CIVILIZATION_LEVEL_FULL_CIV'"
major_at = g.execute(Q % '=').fetchall(); majors = len(major_at)
starts = '{'+','.join(f'{{{x},{y}}}' for x, y in major_at+g.execute(Q % '<>').fetchall())+'}'
code = f'''
local files={{PlayEuropeAgain={q(ynamp+"/Maps/PlayEuropeAgain/PlayEuropeAgain.lua")}, AtlanticAmerica={q(mod+"/Maps/AtlanticAmerica.lua")}, ReliveResources={q(mod+"/Maps/ReliveResources.lua")}, ReliveLayout={q(mod+"/Maps/ReliveLayout.lua")}}}
function include(n) if files[n] then dofile(files[n]) end end
print=function() end
MapConfiguration={{GetValue=function(k) return k=="ResourcesPlacement" and "PLACEMENT_DEFAULT" or k:find("^ReliveAtlantic") and true or "ReliveAtlantic" end}}
local RES={resources}
local START={starts}
local MAJORS={majors}
local W,H,plots=0,0,{{}}
GameInfo={{Features=setmetatable({{}},{{__index=function(_,k) return {{Index=k}} end}}),
 Resources=setmetatable({{}},{{__index=function(_,k) return assert(RES[k],k) and {{Index=k}} end, __call=function() return function() end end}})}}
local north=0; MakeRiverFlowToNorth=function() north=north+1 end
local P={{}}; P.__index=P
function P:GetX() return self.x end function P:GetY() return self.y end function P:GetIndex() return self.y*W+self.x end
function P:IsWater() return self.t>=15 end function P:IsMountain() return self.t<15 and self.t%3==2 end function P:IsNaturalWonder() return false end function P:GetImprovementType() return self.v or -1 end
function P:GetResourceType() return self.r or -1 end function P:GetResourceCount() return self.r and 1 or 0 end
Map={{GetPlotCount=function() return W*H end, GetPlotByIndex=function(i) return plots[i] end,
 GetPlot=function(x,y) if x>=0 and x<W and y>=0 and y<H then return plots[y*W+x] end end,
 GetPlotDistance=function(a,b) local function c(i) local x,y=i%W,math.floor(i/W); return x-(y-y%2)/2,y end
  local q1,r1=c(a); local q2,r2=c(b); return math.max(math.abs(q1-q2),math.abs(r1-r2),math.abs(q1+r1-q2-r2)) end}}
ImprovementBuilder={{SetImprovementType=function(p,k) p.v = k~=-1 and k or nil end}}
ResourceBuilder={{SetResourceType=function(p,k) p.r = k~=-1 and k or nil end,
 CanHaveResource=function(p,k) local v=RES[k]; if p.f==-1 then return v[p.t]==true end return v["f"..p.f]==true end}}
PlayerManager={{GetAliveMajorIDs=function() local l={{}} for i=1,MAJORS do l[i]=i end return l end, GetAliveIDs=function() local l={{}} for i=1,#START do l[i]=i end return l end}}
Players=setmetatable({{}},{{__index=function(_,i) return {{GetStartingPlot=function() return Map.GetPlot(START[i][1],START[i][2]) end}} end}})
print=function(m) if tostring(m):find("WARNING") then warn=(warn or "")..m.."; " end end
local out={{}}
GenerateImportedMap=function(m,c,nw,w,h) local i=GetMapInitData(); assert(i.Width==w and i.Height==h); W,H=w,h
 for x=0,w-1 do for y=0,h-1 do plots[y*w+x]=setmetatable({{x=x,y=y,t=m[x][y][1],f=m[x][y][2]}},P) end end
 for x=0,w-1 do for y=0,h-1 do local t=m[x][y]; local r=t[4]
  out[#out+1]=table.concat({{x,y,t[1],t[2],tostring(t[3]),r[1][1],r[1][2],r[2][1],r[2][2],r[3][1],r[3][2],#t[6]}},",") end end end
dofile({q(mod+"/Maps/ReliveAtlantic.lua")}); local kept={{["5,1"]=7,["9,2"]=8}} ExposedMembers={{YnAMP={{RiverMap=kept}}}} GenerateMap(); assert(north==42) assert(next(kept)==nil and ExposedMembers.YnAMP.RiverMap==kept, "rivers of the last game not forgotten")
-- Again with villages and other resources scattered about: every resource must land on the same tile.
local first={{}} for i=0,W*H-1 do first[i]=plots[i].r or 0 end
math.randomseed(7) for i=0,W*H-1 do local p=plots[i]; p.r = math.random()<0.2 and "RESOURCE_WHEAT" or nil; p.v = math.random()<0.1 and 1 or nil end
PlaceReliveResources(4)
for i=0,W*H-1 do local p=plots[i]; assert((p.r or 0)==first[i], "resource differs at "..p.x..","..p.y); assert(not (p.r and p.v), "village on a resource") end
local res={{}} for i=0,W*H-1 do local p=plots[i]; if p.r then res[#res+1]=p.x..","..p.y..","..p.r..","..(ResourceBuilder.CanHaveResource(p,p.r) and 1 or 0) end end
return table.concat(out,"\\n").."#"..table.concat(res,"\\n").."#"..(warn or "")'''
if L.luaL_loadstring(s, code.encode()) or L.lua_pcall(s, 0, 1, 0): sys.exit('map script: '+L.lua_tolstring(s, -1, None).decode())
T, F, C, R = {}, {}, {}, {}
tiles, placed, warn = L.lua_tolstring(s, -1, None).decode().split('#')
for row in tiles.split('\n'):
    v = row.split(','); p = int(v[0]), int(v[1]); T[p], F[p], C[p] = int(v[2]), int(v[3]), v[4]; R[p] = [int(i) for i in v[5:11]]
def dist(a, b): f = lambda p: (p[0]-(p[1]-(p[1]&1))//2, p[1]); (q1, r1), (q2, r2) = f(a), f(b); return max(abs(q1-q2), abs(r1-r2), abs(q1+r1-q2-r2))
def place(playing):
    """YnAMP's own rule: rows in order; a row that is disabled or within 4 tiles of a start already given is no use."""
    got, all_ = {}, set()
    for c, x, y, off in g.execute("select Civilization,X,Y,DisabledByCivilization from StartPosition where MapName='ReliveAtlantic' and coalesce(AlternateStart,0)=0 order by rowid"):
        if c not in playing: continue
        all_.add(c)
        if c not in got and off not in playing and all(dist((x, y), q) > 4 for q in got.values()): got[c] = (x, y)
    return got, sorted(all_-set(got))
# Countries that stand for the same place in different years, so only one of them plays. Listed: who stays out.
LINEUPS = {'1914': ['RWW_USSR','RWW_FINLAND','RWW_POLAND','RWW_VICHY_FRANCE','RWW_FREE_FRANCE','RWW_AUSTRIA','HUNGARY','RWW_NATIONALIST_SPAIN','RWW_SPAIN_REPUBLIC','RWW_CONFEDERATE_STATES','SSPERSIA'],
    '1939': ['RUSSIA','RWW_VICHY_FRANCE','RWW_FREE_FRANCE','RWW_AUSTRIA','RWW_AUSTRIA_HUNGARY','SPAIN','RWW_SPAIN_REPUBLIC','IRAN'],
    'Vichy': ['RUSSIA','FRANCE','RWW_AUSTRIA_HUNGARY','SPAIN','RWW_NATIONALIST_SPAIN','IRAN'],
    'all three Spains': ['RWW_USSR','RWW_AUSTRIA','RWW_VICHY_FRANCE','IRAN'],
    'both Russias, all of France': ['RWW_AUSTRIA','RWW_SPAIN_REPUBLIC','RWW_NATIONALIST_SPAIN','IRAN'],
    'France and Vichy': ['RWW_USSR','RWW_AUSTRIA','RWW_SPAIN_REPUBLIC','SPAIN','IRAN']}
if lineup:
    import json
    civs = {r[0]: r[1] for r in g.execute('select CivilizationType,StartingCivilizationLevelType from Civilizations')}
    st = [(a[13:], x, y, civs[a].endswith('FULL_CIV')) for a, (x, y) in place({c for c in civs if c[13:] in lineup or not civs[c].endswith('FULL_CIV')})[0].items()]
    json.dump({'T': [[x, y, T[x, y], F[x, y], R[x, y]] for x, y in T], 'res': [r.split(',')[:3] for r in placed.split('\n')], 'starts': st, 'warn': warn}, open(sys.argv[7], 'w')); sys.exit()
W, H = max(x for x, _ in T)+1, max(y for _, y in T)+1; land = {p for p in T if T[p] < 15}
check(len(T) == W*H and (W, H) == (148, 92), f'map script runs: {W}x{H}, {len(land)} land tiles')
def nb(x, y): o = y % 2; return [(x+1,y),(x+o,y-1),(x-1+o,y-1),(x-1,y),(x-1+o,y+1),(x+o,y+1)]
check(all(C[p].startswith('CONTINENT_') for p in land), 'every land tile has a continent: '+str(dict(collections.Counter(C[p][10:] for p in land))))
new = [p for p in T if p[0] < 45]
j = [sum(F[p] == 2 for p in T if a <= p[0] < b) for a, b in ((0, 45), (45, 125), (125, W))]
check(min(j) >= 10, f'rainforest for rubber: America {j[0]}, Africa {j[1]}, Black Sea {j[2]} tiles')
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
check(c.execute("select count(*) from Parameters where Key2='ReliveAtlantic.lua'").fetchone()[0] == c.execute("select count(*) from Parameters where Key2='PlayEuropeAgain.lua'").fetchone()[0] + 7 and
      c.execute("select DefaultValue from Parameters where Key2='ReliveAtlantic.lua' and ConfigurationId='MapName'").fetchone()[0] == 'ReliveAtlantic', 'setup options created')
civs = {r[0] for r in g.execute('select CivilizationType from Civilizations')}
pos = [(a, b, x, y) for a, b, x, y in g.execute("select Civilization,Leader,X,Y from StartPosition where MapName='ReliveAtlantic' and coalesce(AlternateStart,0)=0") if a in civs]
wet = [r for r in pos if (r[2], r[3]) not in land or T[r[2], r[3]] % 3 == 2]; check(not wet, f'{len(pos)} start positions on usable land {wet or ""}')
placed = [r.split(',') for r in placed.split('\n')]; placed = [(int(x), int(y), k, v) for x, y, k, v in placed]
check(not warn, 'every resource site found a tile '+warn); odd = collections.Counter(k[9:] for _, _, k, v in placed if v == '0')
print('      resources America / rest', {k[9:]: (sum(q == k and x < 45 for x, _, q, _ in placed), sum(q == k and x >= 45 for x, _, q, _ in placed)) for k in sorted({p[2] for p in placed})})
print('      on terrain where Relive would not put them by itself', dict(odd))
lost = {}
for title, out in LINEUPS.items():
    here, gone = place({c for c in civs if c[13:] not in out}); gone = [c for c in gone if c[13:] not in out]
    if gone: lost[title] = gone
check(not lost, f'YnAMP can give every country and city-state its own start, whoever plays {lost or ""}')
at = {a for a, _, _, _ in pos}; check(set(pool) <= at and len(pool) == 34, f'all {len(pool)} city-states have a place {set(pool)-at or ""}')
hit = [(k[9:], x, y) for x, y, k, _ in placed if (x, y) in {(x, y) for _, _, x, y in pos}]; check(not hit, f'no resource on a start tile {hit or ""}')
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
RC = {'COAL':(20,20,20),'IRON':(225,110,40),'OIL':(150,50,200),'ALUMINUM':(200,205,215),'CHROMIUM':(0,220,220),'TUNGSTEN':(255,235,60),'URANIUM':(120,255,60),'NITER':(255,170,190),'RUBBER':(255,255,255),'HORSES':(120,70,20)}
for x, y, k, _ in placed:
    for u in range(-1, S+1):
        for v in range(-1, S+1): px(x*S+(S//2 if y%2 else 0)+u, (H-1-y)*S+v, RC.get(k[9:], (150,150,150)) if 0 <= u < S and 0 <= v < S else (0,0,0))
ch = lambda k, b: struct.pack('>I', len(b))+k+b+struct.pack('>I', zlib.crc32(k+b))
open(png, 'wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR', struct.pack('>IIBBBBB', W*S+S//2, H*S, 8, 2, 0, 0, 0))+ch(b'IDAT', zlib.compress(b''.join(b'\0'+bytes(r) for r in im)))+ch(b'IEND', b''))
print('ALL CHECKS PASSED' if not bad else f'{len(bad)} FAILED')
