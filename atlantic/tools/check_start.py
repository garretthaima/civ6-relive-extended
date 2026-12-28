"""python -I tools/check_start.py <64-bit lua51.dll> <map.json from check_map.py> <DebugGameplay copy>: plays ReliveAtlanticCities.lua against a pretend game on the real map."""
import ctypes, json, os, re, sqlite3, sys
L = ctypes.CDLL(sys.argv[1]); vp = ctypes.c_void_p; ci = ctypes.c_int; L.luaL_newstate.restype = vp; L.lua_tolstring.restype = ctypes.c_char_p
for f, a in (('luaL_openlibs', [vp]), ('luaL_loadstring', [vp, ctypes.c_char_p]), ('lua_pcall', [vp, ci, ci, ci]), ('lua_tolstring', [vp, ci, vp])): getattr(L, f).argtypes = a
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ReliveAtlantic', 'Scripts', 'ReliveAtlanticCities.lua'); src = open(here, encoding='utf-8').read()
m = json.load(open(sys.argv[2])); db = sqlite3.connect(f'file:{sys.argv[3]}?mode=ro', uri=True); T = {(x, y): (t, f) for x, y, t, f, _ in m['T']}; RIV = {(x, y) for x, y, _, _, r in m['T'] if any(v not in (-1, 0) for v in r)}; bad = 0
def say(ok, what):
    global bad; print('ok   ' if ok else 'FAIL ', what); bad += not ok
rng = int(db.execute("select Value from GlobalParameters where Name='CITY_MIN_RANGE'").fetchone()[0])
civs = {c: [(int(a), int(b), int(p), n) for a, b, p, n in re.findall(r'\{ (\d+), (\d+), (\d+), "([^"]+)" \}', r)] for c, r in re.findall(r'^\t(CIVILIZATION_\w+) = \{(.*)\},$', src, re.M)}
cities = [c[:2] for l in civs.values() for c in l]
def dist(a, b):
    (q, r), (s, t) = [(x-(y-(y & 1))//2, y) for x, y in (a, b)]; return max(abs(q-s), abs(r-t), abs(q+r-s-t))
say(all(db.execute('select 1 from Civilizations where CivilizationType=?', (c,)).fetchone() for c in civs) and len(civs) == 12, f'{len(civs)} countries, all in Relive, {len(cities)} cities')
say(all(dist(a, b) > rng for i, a in enumerate(cities) for b in cities[:i]), f'all cities more than {rng} tiles apart')
say(all(p in T and T[p][0] < 15 and T[p][0] % 3 != 2 and T[p][1] != 1 for p in cities), 'all on land that can hold a city')
mem = sqlite3.connect(':memory:'); db.backup(mem); mem.executescript(open(os.path.join(os.path.dirname(here), '..', 'Data', 'Positions.sql'), encoding='utf-8').read())
start = {}      # the first row of each country, as YnAMP takes it
for c, x, y in mem.execute("select Civilization,X,Y from StartPosition where MapName='ReliveAtlantic' and Leader is null and coalesce(AlternateStart,0)=0 order by rowid"): start.setdefault(c, (x, y))
pool = re.findall(r"\('(CIVILIZATION_\w+)'\)", open(os.path.join(os.path.dirname(here), '..', 'Data', 'CityStates.sql'), encoding='utf-8').read())
say(all(start[c] == l[0][:2] for c, l in civs.items()), 'every capital stands on its own start')
minors = {c: start[c] for c in pool}; gone = sorted(c for c, p in minors.items() if any(dist(p, q) <= rng for q in cities))
say(len(minors) == 34 and not gone, f'none of the {len(minors)} city-states is in the way of a starting city {gone or ""}')
say(all(dist(a, b) > rng for i, a in enumerate(minors.values()) for b in list(minors.values())[:i]), 'nor of another city-state')
say(all(T[p][0] < 15 and T[p][0] % 3 != 2 for p in minors.values()), 'all of them on land that can hold a city')
print('      city-states that make room:', ', '.join(c[13:] for c in gone), '| stay:', ', '.join(c[13:] for c in minors if c not in gone))
stub = '''
S=0 P={} B={} KILLED={} FAILAT=nil LOG={}
local function d(x1,y1,x2,y2) local a,b=x1-(y1-y1%2)/2,x2-(y2-y2%2)/2 return math.max(math.abs(a-b),math.abs(y1-y2),math.abs(a+y1-b-y2)) end
GlobalParameters={CITY_MIN_RANGE=RNG}; GameInfo=INFO GameInfo.Units={UNIT_SETTLER={Index=7}}; GameInfo.Improvements={[5]={ImprovementType="IMPROVEMENT_GOODY_HUT"}} ImprovementBuilder={SetImprovementType=function(p,i) p.v=i end} GameConfiguration={GetValue=function() return OPT end}; MapConfiguration={GetValue=function() return "ReliveAtlantic" end}
local plots={} Map={GetPlotDistance=d,GetPlot=function(x,y) local k=y*148+x local t=LAND[k] if not t or x<0 or x>147 then return nil end
 if not plots[k] then local p={x=x,y=y,k=k,f=t[2],own=-1,dis=-1,won=-1,v=-1} plots[k]=p if HUTS and t[1]==15 and t[2]==-1 then p.f=GameInfo.Features.FEATURE_SUK_KELP.Index elseif HUTS and t[1]<15 then p.v=5 end
  function p:GetX() return x end function p:GetY() return y end function p:GetIndex() return k end function p:GetFeatureType() return self.f end function p:IsNaturalWonder() return false end
  function p:GetImprovementType() return self.v end
  function p:GetTerrainType() return t[1] end function p:IsWater() return t[1]>14 end function p:IsLake() return false end function p:IsMountain() return t[1]<15 and t[1]%3==2 end function p:IsHills() return t[1]<15 and t[1]%3==1 end
  function p:IsRiver() return t[3]==1 end function p:GetResourceType() return RES[k] or -1 end function p:GetOwner() return self.own end function p:GetDistrictType() return self.dis end function p:GetWonderType() return self.won end function p:IsCity() return self.city~=nil end end
 return plots[k] end}
local function byplot(k) return Map.GetPlot(k%148,(k-k%148)/148) end
local function putd(c,i,_,k) local p=byplot(k) BUILT=BUILT+1 if REFUSE or p.own~=c.o or p.dis~=-1 or p.city or p:IsMountain() or p:GetResourceType()~=-1 or d(p.x,p.y,c.x,c.y)>3 or p.v~=-1 or p.f==GameInfo.Features.FEATURE_SUK_KELP.Index then return end p.dis=i p.town=c end
local function putb(c,i,_,k) local p=byplot(k) if REFUSE then return end local r=GameInfo.Buildings[i]
 if r.w then if WONDER[i] then return end if p.own~=c.o or p.dis~=-1 or p.won~=-1 or p.city or p:GetResourceType()~=-1 then return end p.won=i WONDER[i]=c.name elseif r.d~="DISTRICT_CITY_CENTER" then local x=GameInfo.Districts[p.dis] if not x or not (x.DistrictType==r.d or ALT[x.DistrictType]==r.d) then return end elseif not p.city then return end c.b[i]=true end
WorldBuilder={CityManager=function() return {SetPlotOwner=function(_,x,y,o) local p=Map.GetPlot(x,y) assert(p.own==-1,"tile already owned") p.own=o end,CreateDistrict=function(_,c,i,a,k) putd(c,i,a,k) end,CreateBuilding=function(_,c,i,a,k) putb(c,i,a,k) end} end}
BUILT=0 WONDER={} GameEvents={OnGameTurnStarted={Add=function(f) TURN=f end}}
TerrainBuilder={SetFeatureType=function(p,f) p.f=f end}; CityManager={GetCity=function(o,i) return P[o].c[i] end,GetCityAt=function(x,y) return Map.GetPlot(x,y).city end}; UnitManager={Kill=function(u) for i,v in ipairs(P[u.o].u) do if v==u then table.remove(P[u.o].u,i) return end end error("no unit") end}
local function iter(t) return function() local i=0 return function() i=i+1 if t[i] then return i,t[i] end end end end
Players={} PlayerConfigurations={}
function ADD(civ,major,x,y) local id=#B+100 B[#B+1]=id local p={civ=civ,major=major,u={},c={}} P[id]=p
 for _,t in ipairs(major and {7,7,7,1,2} or {7,1}) do local u={o=id} function u:GetType() return t end function u:GetX() return x end function u:GetY() return y end table.insert(p.u,u) end
 PlayerConfigurations[id]={GetCivilizationTypeName=function() return civ end}
 Players[id]={GetID=function() return id end,GetStartingPlot=function() return Map.GetPlot(x,y) end,GetTreasury=function() return {ChangeGoldBalance=function(_,g) p.gold=(p.gold or 0)+g end} end,GetUnits=function() return {Members=iter(p.u)} end,GetCities=function() return {GetCount=function() return #p.c end,Create=function(_,cx,cy)
   if FAILAT==cx*1000+cy then return nil end
   for _,o in pairs(P) do for _,k in ipairs(o.c) do if d(k.x,k.y,cx,cy)<=RNG then return nil end end end
   local c={x=cx,y=cy,n=#p.c==0 and 4 or 1} function c:SetName(s) self.name=s end function c:GetPopulation() return self.n end function c:ChangePopulation(k) self.n=self.n+k end c.o=id c.b={} function c:GetX() return cx end function c:GetY() return cy end function c:GetOwner() return id end function c:GetID() return #p.c end
   function c:GetBuildings() return {HasBuilding=function(_,i) return c.b[i]==true end} end function c:GetBuildQueue() return {CreateIncompleteBuilding=function(_,i,k) putb(c,i,100,k) end,CreateIncompleteDistrict=function(_,i,k) putd(c,i,100,k) end} end
   local h=Map.GetPlot(cx,cy) h.city=c h.dis=GameInfo.Districts.DISTRICT_CITY_CENTER.Index h.own=id for y=cy-1,cy+1 do for x=cx-1,cx+1 do if d(x,y,cx,cy)==1 then local q=Map.GetPlot(x,y) if q and q.own==-1 then q.own=id end end end end
   table.insert(p.c,c) return c end} end} return p end
local function ids(m) return function() local r={} for _,i in ipairs(B) do if P[i].major==m and (#P[i].u+#P[i].c>0) then r[#r+1]=i end end return r end end
PlayerManager={GetAliveMajorIDs=ids(true),GetAliveMinorIDs=ids(false)}
LuaEvents={NewGameInitialized={Add=function(f) GO=f end}}; Events={CityInitialized={Add=function(f) NAMED=f end}}
print=function(s) LOG[#LOG+1]=s end function errs() local n=0 for _,l in ipairs(LOG) do if l:find("RATL_ERROR") then n=n+1 LAST=l end end return n end
function settlers(p) local n=0 for _,u in ipairs(p.u) do if u:GetType()==7 then n=n+1 end end return n end
'''.replace('RNG', str(rng))
info = 'INFO={Resources={},Features={},Terrains={},Districts={},Buildings={}} ALT={} '
for tab, key, extra in (('Resources','ResourceType','ResourceClassType'),('Features','FeatureType',''),('Terrains','TerrainType',''),('Districts','DistrictType',''),('Buildings','BuildingType','')):
    for i, r in enumerate(db.execute(f'select {key}{","+extra if extra else ""}{",IsWonder,PrereqDistrict" if tab == "Buildings" else ""} from {tab} order by rowid')):
        info += f'do local r={{Index={i},{key}="{r[0]}"'+(f',ResourceClassType="{r[1]}"' if extra else '')+(f',w={"true" if r[1] else "false"},d="{r[2]}"' if tab == 'Buildings' else '')+f'}} INFO.{tab}[{i}]=r INFO.{tab}[r.{key}]=r end\n'
info += ' '.join(f'ALT.{a}="{b}"' for a, b in db.execute('select CivUniqueDistrictType,ReplacesDistrictType from DistrictReplaces'))+'\n'
ri = {r[0]: i for i, r in enumerate(db.execute('select ResourceType from Resources order by rowid'))}
info += 'LAND={'+','.join(f'[{y*148+x}]={{{t},{f},{int((x, y) in RIV)}}}' for (x, y), (t, f) in T.items())+'} RES={'+','.join(f'[{int(y)*148+int(x)}]={ri[r]}' for x, y, r in m['res'])+'}\n'
stub = info+stub
trait = {b: t for b, t in db.execute('select BuildingType,TraitType from Buildings where TraitType is not null union select DistrictType,TraitType from Districts where TraitType is not null')}
has = {}
for c, t in db.execute('select CivilizationType,TraitType from CivilizationTraits'): has.setdefault(t, set()).add(c)
stub += 'ONLY={'+','.join(f'{b}={{'+','.join(f'{c}=true' for c in sorted(has.get(t, ())))+'}' for b, t in trait.items())+'''}
function legal() for id,p in pairs(P) do for _,c in ipairs(p.c) do for i in pairs(c.b) do local b=GameInfo.Buildings[i].BuildingType assert(not ONLY[b] or ONLY[b][p.civ],b.." in "..c.name.." of "..p.civ) end end end end
function towns(p) local t={} for _,c in ipairs(p.c) do t[#t+1]=c.name end return table.concat(t,",") end
function complete() assert(errs()==0,LAST) legal() for _,l in ipairs(LOG) do if l:find("RATL_BUILD") then assert(l:find("|missing $"),l) end end end
'''
q = lambda s: '"'+s+'"'; add = lambda c, mj: f'{c[13:]}=ADD({q(c)},{"true" if mj else "false"},{start[c][0]},{start[c][1]}) '
full = ''.join(add(c, True) for c in civs)+''.join(add(c, False) for c in minors)
def swap(**new):      # the full game with other leaders: old name = new names
    return ''.join(''.join(add('CIVILIZATION_'+n, True) for n in new.get(c[13:], c[13:]).split()) for c in civs)+''.join(add(c, False) for c in minors)
counts = ' '.join(f'assert(#{c[13:]}.c=={len(l)},"{c}") assert(settlers({c[13:]})==1) assert(#{c[13:]}.u==3)'+''.join(f' assert({c[13:]}.c[{i+1}].x=={x[0]} and {c[13:]}.c[{i+1}].n=={max(x[2], 4 if not i else 1)} and {c[13:]}.c[{i+1}].name=={q(x[3])})' for i, x in enumerate(l)) for c, l in civs.items())
tests = {
 'full game: every city, size and name; one settler left; other units kept': full+'GO() assert(errs()==0,LAST) '+counts,
 'every district, building and wonder is placed at once': full+'GO() assert(errs()==0,LAST) for _,l in ipairs(LOG) do if l:find("RATL_BUILD") then DUMP=(DUMP or "")..l.."\\n" assert(l:find("|missing $"),l) end end local n=BUILT TURN() assert(BUILT==n and ENGLAND.gold==100 and ROME.gold==300)',
 'a game that refuses at first gets it all on turn 1, once': full+'REFUSE=true GO() assert(errs()==0,LAST) REFUSE=false TURN() assert(errs()==0,LAST) local n=BUILT TURN() assert(BUILT==n and WONDER[GameInfo.Buildings.BUILDING_BIG_BEN.Index]=="London")',
 'kelp and villages everywhere keep nothing out': 'HUTS=true '+full+'GO() assert(errs()==0,LAST) for _,l in ipairs(LOG) do if l:find("RATL_BUILD") then assert(l:find("|missing $"),l) end end',
 'a game that always refuses only logs it': full+'REFUSE=true GO() TURN() assert(errs()>20 and #GERMANY.c==3)',
 'exactly the city-states in the way leave': full+'GO() '+' '.join(f'assert(#{c[13:]}.u=={0 if c in gone else 2},"{c}")' for c in minors),
 'names survive a rename by the maps pack, later renames stay': full+'GO() for id,p in pairs(P) do for i,c in ipairs(p.c) do local n=c.name c.name="x" NAMED(id,i,c.x,c.y) assert(c.name==n) c.name="mine" NAMED(id,i,c.x,c.y) assert(c.name=="mine") end end',
 'every building of the full game may stand in its country': full+'GO() complete()',
 'Republican Spain, the USSR and Vichy France get the cities': swap(SPAIN='RWW_SPAIN_REPUBLIC', RUSSIA='RWW_USSR', FRANCE='RWW_VICHY_FRANCE')+'GO() complete() assert(towns(RWW_SPAIN_REPUBLIC)=="Madrid,Valencia" and towns(RWW_USSR)=="St. Petersburg,Moscow,Odessa" and towns(RWW_VICHY_FRANCE)=="Paris,Marseille,Algiers") assert(settlers(RWW_USSR)==1 and settlers(RWW_SPAIN_REPUBLIC)==1 and RWW_USSR.gold==100 and RWW_SPAIN_REPUBLIC.gold==300 and RWW_VICHY_FRANCE.gold==100) assert(WONDER[GameInfo.Buildings.BUILDING_HERMITAGE.Index]=="St. Petersburg")',
 'Nationalist Spain and Free France get them too': swap(SPAIN='RWW_NATIONALIST_SPAIN', FRANCE='RWW_FREE_FRANCE')+'GO() complete() assert(towns(RWW_NATIONALIST_SPAIN)=="Madrid,Valencia" and towns(RWW_FREE_FRANCE)=="Paris,Marseille,Algiers")',
 'Russia and the USSR share, in any order': swap(RUSSIA='RWW_USSR RUSSIA')+'GO() complete() assert(towns(RUSSIA)=="St. Petersburg,Odessa" and towns(RWW_USSR)=="Moscow" and settlers(RUSSIA)==1 and settlers(RWW_USSR)==2 and RWW_USSR.gold==300)',
 'all three Spains share': swap(SPAIN='RWW_NATIONALIST_SPAIN RWW_SPAIN_REPUBLIC SPAIN')+'GO() complete() assert(towns(SPAIN)=="Madrid" and towns(RWW_SPAIN_REPUBLIC)=="Valencia" and towns(RWW_NATIONALIST_SPAIN)=="" and settlers(RWW_NATIONALIST_SPAIN)==3 and settlers(SPAIN)==2)',
 'the two Spains without Alfonso: the Republic first': swap(SPAIN='RWW_NATIONALIST_SPAIN RWW_SPAIN_REPUBLIC')+'GO() complete() assert(towns(RWW_SPAIN_REPUBLIC)=="Madrid,Valencia" and towns(RWW_NATIONALIST_SPAIN)=="")',
 'all three Frances share': swap(FRANCE='RWW_FREE_FRANCE RWW_VICHY_FRANCE FRANCE')+'GO() complete() assert(towns(FRANCE)=="Paris,Marseille" and towns(RWW_FREE_FRANCE)=="Algiers" and settlers(RWW_VICHY_FRANCE)==3)',
 'no city-state is lost whichever of them play': swap(SPAIN='RWW_NATIONALIST_SPAIN RWW_SPAIN_REPUBLIC SPAIN', FRANCE='RWW_FREE_FRANCE RWW_VICHY_FRANCE FRANCE', RUSSIA='RWW_USSR RUSSIA')+'GO() complete() '+' '.join(f'assert(#{c[13:]}.u==2,"{c}")' for c in minors),
 'a country without a list starts as usual': full+'local p=ADD("CIVILIZATION_BRAZIL",true,40,50) GO() assert(#p.c==0 and settlers(p)==3)',
 'Hungary in the game keeps Budapest free': full+'local p=ADD("CIVILIZATION_HUNGARY",true,101,40) GO() assert(errs()==0,LAST) for _,c in ipairs(RWW_AUSTRIA_HUNGARY.c) do assert(c.name~="Budapest") end assert(#RWW_AUSTRIA_HUNGARY.c==2 and settlers(p)==3)',
 'a capital that fails leaves the country its settlers': full+f'FAILAT={civs["CIVILIZATION_ROME"][0][0]*1000+civs["CIVILIZATION_ROME"][0][1]} GO() assert(#ROME.c==0 and settlers(ROME)==3 and errs()==1 and #GERMANY.c==3)',
 'checkbox off': 'assert(GO==nil and NAMED==nil)', 'checkbox off (0)': 'assert(GO==nil and NAMED==nil)'}
for name, code in tests.items():
    s = L.luaL_newstate(); L.luaL_openlibs(s); opt = 'OPT='+('0' if '(0)' in name else 'false' if 'off' in name else 'true')
    r = L.luaL_loadstring(s, '\n'.join((stub, opt, 'do '+src+'\nend', code)).encode()) or L.lua_pcall(s, 0, 0, 0)
    if 'at once' in name:
        L.lua_getfield.argtypes = [vp, ci, ctypes.c_char_p]; L.lua_getfield(s, -10002, b'DUMP'); t = L.lua_tolstring(s, -1, None); dump = (t or b'').decode(); L.lua_settop.argtypes = [vp, ci]; L.lua_settop(s, -2)
    say(not r, name+(' '+L.lua_tolstring(s, -1, None).decode() if r else ''))
print(dump); print('PROBLEMS' if bad else 'ALL CHECKS PASSED'); sys.exit(bool(bad))
