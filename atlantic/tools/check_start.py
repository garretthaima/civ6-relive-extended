"""python -I tools/check_start.py <64-bit lua51.dll> <map.json from check_map.py> <DebugGameplay copy>: plays ReliveAtlanticCities.lua against a pretend game on the real map."""
import ctypes, json, os, re, sqlite3, sys
L = ctypes.CDLL(sys.argv[1]); vp = ctypes.c_void_p; ci = ctypes.c_int; L.luaL_newstate.restype = vp; L.lua_tolstring.restype = ctypes.c_char_p
for f, a in (('luaL_openlibs', [vp]), ('luaL_loadstring', [vp, ctypes.c_char_p]), ('lua_pcall', [vp, ci, ci, ci]), ('lua_tolstring', [vp, ci, vp])): getattr(L, f).argtypes = a
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ReliveAtlantic', 'Scripts', 'ReliveAtlanticCities.lua'); src = open(here, encoding='utf-8').read()
m = json.load(open(sys.argv[2])); db = sqlite3.connect(f'file:{sys.argv[3]}?mode=ro', uri=True); T = {(x, y): (t, f) for x, y, t, f, _ in m['T']}; bad = 0
def say(ok, what):
    global bad; print('ok   ' if ok else 'FAIL ', what); bad += not ok
rng = int(db.execute("select Value from GlobalParameters where Name='CITY_MIN_RANGE'").fetchone()[0])
civs = {c: [(int(a), int(b), int(p), n) for a, b, p, n in re.findall(r'\{ (\d+), (\d+), (\d+), "([^"]+)" \}', r)] for c, r in re.findall(r'^\t(CIVILIZATION_\w+) = \{(.*)\},$', src, re.M)}
cities = [c[:2] for l in civs.values() for c in l]
def dist(a, b):
    (q, r), (s, t) = [(x-(y-(y & 1))//2, y) for x, y in (a, b)]; return max(abs(q-s), abs(r-t), abs(q+r-s-t))
say(all(db.execute('select 1 from Civilizations where CivilizationType=?', (c,)).fetchone() for c in civs) and len(civs) == 10, f'{len(civs)} countries, all in Relive, {len(cities)} cities')
say(all(dist(a, b) > rng for i, a in enumerate(cities) for b in cities[:i]), f'all cities more than {rng} tiles apart')
say(all(p in T and T[p][0] < 15 and T[p][0] % 3 != 2 and T[p][1] != 1 for p in cities), 'all on land that can hold a city')
start = {'CIVILIZATION_'+s[0]: (s[1], s[2]) for s in m['starts']}
say(all(start[c] == l[0][:2] for c, l in civs.items()), 'every capital stands on its own start')
minors = {'CIVILIZATION_'+s[0]: (s[1], s[2]) for s in m['starts'] if not s[3]}; gone = sorted(c for c, p in minors.items() if any(dist(p, q) <= rng for q in cities))
print('      city-states that make room:', ', '.join(c[13:] for c in gone), '| stay:', ', '.join(c[13:] for c in minors if c not in gone))
stub = '''
S=0 P={} B={} KILLED={} FAILAT=nil LOG={}
local function d(x1,y1,x2,y2) local a,b=x1-(y1-y1%2)/2,x2-(y2-y2%2)/2 return math.max(math.abs(a-b),math.abs(y1-y2),math.abs(a+y1-b-y2)) end
GlobalParameters={CITY_MIN_RANGE=RNG}; GameInfo={Units={UNIT_SETTLER={Index=7}}}; GameConfiguration={GetValue=function() return OPT end}; MapConfiguration={GetValue=function() return "ReliveAtlantic" end}
local plots={} Map={GetPlotDistance=d,GetPlot=function(x,y) local k=y*148+x plots[k]=plots[k] or {f=x%3-1,GetX=function() return x end,GetY=function() return y end,GetIndex=function() return k end,GetFeatureType=function(s) return s.f end,IsNaturalWonder=function() return false end} return plots[k] end}
TerrainBuilder={SetFeatureType=function(p,f) p.f=f end}; CityManager={GetCity=function(o,i) return P[o].c[i] end}; UnitManager={Kill=function(u) for i,v in ipairs(P[u.o].u) do if v==u then table.remove(P[u.o].u,i) return end end error("no unit") end}
local function iter(t) return function() local i=0 return function() i=i+1 if t[i] then return i,t[i] end end end end
Players={} PlayerConfigurations={}
function ADD(civ,major,x,y) local id=#B+100 B[#B+1]=id local p={civ=civ,major=major,u={},c={}} P[id]=p
 for _,t in ipairs(major and {7,7,7,1,2} or {7,1}) do local u={o=id} function u:GetType() return t end function u:GetX() return x end function u:GetY() return y end table.insert(p.u,u) end
 PlayerConfigurations[id]={GetCivilizationTypeName=function() return civ end}
 Players[id]={GetID=function() return id end,GetStartingPlot=function() return Map.GetPlot(x,y) end,GetUnits=function() return {Members=iter(p.u)} end,GetCities=function() return {GetCount=function() return #p.c end,Create=function(_,cx,cy)
   if Map.GetPlot(cx,cy).f~=-1 or FAILAT==cx*1000+cy then return nil end
   for _,o in pairs(P) do for _,k in ipairs(o.c) do if d(k.x,k.y,cx,cy)<=RNG then return nil end end end
   local c={x=cx,y=cy,n=#p.c==0 and 4 or 1} function c:SetName(s) self.name=s end function c:GetPopulation() return self.n end function c:ChangePopulation(k) self.n=self.n+k end table.insert(p.c,c) return c end} end} return p end
local function ids(m) return function() local r={} for _,i in ipairs(B) do if P[i].major==m and (#P[i].u+#P[i].c>0) then r[#r+1]=i end end return r end end
PlayerManager={GetAliveMajorIDs=ids(true),GetAliveMinorIDs=ids(false)}
LuaEvents={NewGameInitialized={Add=function(f) GO=f end}}; Events={CityInitialized={Add=function(f) NAMED=f end}}
print=function(s) LOG[#LOG+1]=s end function errs() local n=0 for _,l in ipairs(LOG) do if l:find("RATL_ERROR") then n=n+1 LAST=l end end return n end
function settlers(p) local n=0 for _,u in ipairs(p.u) do if u:GetType()==7 then n=n+1 end end return n end
'''.replace('RNG', str(rng))
q = lambda s: '"'+s+'"'; add = lambda c, mj: f'{c[13:]}=ADD({q(c)},{"true" if mj else "false"},{start[c][0]},{start[c][1]}) '
full = ''.join(add(c, True) for c in civs)+''.join(add(c, False) for c in minors)
counts = ' '.join(f'assert(#{c[13:]}.c=={len(l)},"{c}") assert(settlers({c[13:]})==1) assert(#{c[13:]}.u==3)'+''.join(f' assert({c[13:]}.c[{i+1}].x=={x[0]} and {c[13:]}.c[{i+1}].n=={max(x[2], 4 if not i else 1)} and {c[13:]}.c[{i+1}].name=={q(x[3])})' for i, x in enumerate(l)) for c, l in civs.items())
tests = {
 'full game: every city, size and name; one settler left; other units kept': full+'GO() assert(errs()==0,LAST) '+counts,
 'exactly the city-states in the way leave': full+'GO() '+' '.join(f'assert(#{c[13:]}.u=={0 if c in gone else 2},"{c}")' for c in minors),
 'names survive a rename by the maps pack, later renames stay': full+'GO() for id,p in pairs(P) do for i,c in ipairs(p.c) do local n=c.name c.name="x" NAMED(id,i,c.x,c.y) assert(c.name==n) c.name="mine" NAMED(id,i,c.x,c.y) assert(c.name=="mine") end end',
 'a country without a list starts as usual': full+'local p=ADD("CIVILIZATION_BRAZIL",true,40,50) GO() assert(#p.c==0 and settlers(p)==3)',
 'Hungary in the game keeps Budapest free': full+'local p=ADD("CIVILIZATION_HUNGARY",true,101,40) GO() assert(errs()==0,LAST) for _,c in ipairs(RWW_AUSTRIA_HUNGARY.c) do assert(c.name~="Budapest") end assert(#RWW_AUSTRIA_HUNGARY.c==2 and settlers(p)==3)',
 'a capital that fails leaves the country its settlers': full+f'FAILAT={civs["CIVILIZATION_ROME"][0][0]*1000+civs["CIVILIZATION_ROME"][0][1]} GO() assert(#ROME.c==0 and settlers(ROME)==3 and errs()==1 and #GERMANY.c==3)',
 'checkbox off': 'assert(GO==nil and NAMED==nil)', 'checkbox off (0)': 'assert(GO==nil and NAMED==nil)'}
for name, code in tests.items():
    s = L.luaL_newstate(); L.luaL_openlibs(s); opt = 'OPT='+('0' if '(0)' in name else 'false' if 'off' in name else 'true')
    r = L.luaL_loadstring(s, '\n'.join((stub, opt, 'do '+src+'\nend', code)).encode()) or L.lua_pcall(s, 0, 0, 0)
    say(not r, name+(' '+L.lua_tolstring(s, -1, None).decode() if r else ''))
print('PROBLEMS' if bad else 'ALL CHECKS PASSED'); sys.exit(bool(bad))
