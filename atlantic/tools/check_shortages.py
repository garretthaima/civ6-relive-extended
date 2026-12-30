"""python -I tools/check_shortages.py <DebugGameplay copy> <64-bit lua51.dll>: runs Shortages.sql on an in-memory copy and plays ReliveAtlanticShortages.lua against a pretend game."""
import ctypes, sqlite3, sys, os
here = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ReliveAtlantic')); bad = []
read = lambda *p: open(os.path.join(here, *p), encoding='utf-8').read()
src = read('Scripts', 'ReliveAtlanticShortages.lua')
f = sqlite3.connect(f'file:{sys.argv[1]}?mode=ro', uri=True); c = sqlite3.connect(':memory:', isolation_level=None); f.backup(c); q = lambda s, *a: c.execute(s, a).fetchall()
c.create_function('Make_Hash', 1, lambda t: hash(t) & 0x7fffffff)
# The wishes hang on our strategy only, never on a leader or an agenda, and nothing of the game's own changes
tables = ('Strategies', 'StrategyConditions', 'Strategy_Priorities', 'AiLists', 'AiFavoredItems', 'Modifiers', 'TraitModifiers')
old = {t: set(q(f'select * from {t}')) for t in tables}; fk = set(q('pragma foreign_key_check'))
c.executescript(read('Data', 'Shortages.sql'))
if set(q('pragma foreign_key_check')) - fk: bad.append(('broken references', set(q('pragma foreign_key_check')) - fk))
for t in tables:
    if old[t] - set(q(f'select * from {t}')): bad.append((t, 'lost rows'))
if old['Modifiers'] != set(q('select * from Modifiers')) or old['TraitModifiers'] != set(q('select * from TraitModifiers')): bad.append('gives a bonus')
got = q("select s.StrategyType, s.NumConditionsNeeded, l.System, i.Item, i.Favored, i.Value, l.LeaderType, l.AgendaType from Strategies s join Strategy_Priorities p using(StrategyType) join AiLists l using(ListType) join AiFavoredItems i using(ListType) where s.StrategyType like 'STRATEGY_RATL_%' order by 1")
print(*got, sep='\n')
if got != [('STRATEGY_RATL_SUBMARINES', 1, 'UnitPromotionClasses', 'PROMOTION_CLASS_SUBMARINE', 1, 300, None, None)]: bad.append('wishes')
for s, h in [('STRATEGY_RATL_SUBMARINES', 'RATL_NeedsSubmarines')]:
    if sorted(q('select ConditionFunction, StringValue, Disqualifier from StrategyConditions where StrategyType=?', s), key=str) != [('Call Lua Function', h, 0), ('Is Not Major', None, 1)]: bad.append((s, 'conditions'))
    if f'GameEvents.{h}.Add(' not in src: bad.append((h, 'missing in the script'))
if not q("select 1 from UnitPromotionClasses where PromotionClassType='PROMOTION_CLASS_SUBMARINE'"): bad.append('unknown wish')
# What the script takes for granted
sub = q("select PrereqTech, PromotionClass, Domain from Units where UnitType='UNIT_GW_SUBMARINE'"); print('submarine:', sub)
own = q("select u.UnitType, u.PrereqTech from Units u where PromotionClass='PROMOTION_CLASS_SUBMARINE' and TraitType in (select TraitType from CivilizationTraits where CivilizationType='CIVILIZATION_GERMANY' union select t.TraitType from LeaderTraits t join CivilizationLeaders using(LeaderType) where CivilizationType='CIVILIZATION_GERMANY')"); print('German submarines:', own)
if not sub or sub[0][0] is None or sub[0][1] != 'PROMOTION_CLASS_SUBMARINE' or any(t != sub[0][0] for _, t in own[:1]): bad.append('submarine technology')
if not q("select 1 from Improvement_ValidResources where ImprovementType='IMPROVEMENT_MINE' and ResourceType='RESOURCE_COAL'") or q("select BuildCharges from Units where UnitType='UNIT_BUILDER'")[0][0] < 1: bad.append('coal mines')
for n in 'CIVILIZATION_ENGLAND', 'CIVILIZATION_GERMANY':
    if not q('select 1 from Civilizations where CivilizationType=?', n) or n not in src: bad.append(n)

L = ctypes.CDLL(sys.argv[2]); vp = ctypes.c_void_p; ci = ctypes.c_int; L.luaL_newstate.restype = vp; L.lua_tolstring.restype = ctypes.c_char_p
for n, a in (('luaL_openlibs', [vp]), ('luaL_loadstring', [vp, ctypes.c_char_p]), ('lua_pcall', [vp, ci, ci, ci]), ('lua_tolstring', [vp, ci, vp])): getattr(L, n).argtypes = a
# A strip of 30 tiles; tiles 0 to 19 are one island, 20 to 29 another
stub = '''
CIVS={[0]="GERMANY","ENGLAND","FRANCE"}; HUMAN={}; TECH={}; CITIES={[0]=3,3,3}; P={}; UNITS={[0]={},{},{}}; PLOTS={}; MOVED={}; MINES=0; NOW=30;
local function U(d,c,r,p,b) return {Domain="DOMAIN_"..d,Combat=c,RangedCombat=r,Bombard=b or 0,PromotionClass="PROMOTION_CLASS_"..p} end
GameInfo={Units={INF=U("LAND",40,0,"INFANTRY"),SCOUT=U("LAND",20,0,"RECON"),GUN=U("LAND",20,0,"ARTILLERY",50),SNIPER=U("LAND",30,40,"RANGED"),SHIP=U("SEA",50,0,"DESTROYER"),SUB=U("SEA",50,0,"SUBMARINE"),BUILDER=U("LAND",0,0,"NONE"),UNIT_GW_SUBMARINE={PrereqTech="T_SUB"}},
 Technologies={T_SUB={Index="T_SUB"},T_COAL={Index="T_COAL"}},Resources={RESOURCE_COAL={Index=7,PrereqTech="T_COAL"}},Improvements={IMPROVEMENT_MINE={Index=5}}}
GameInfo.Units.BUILDER.UnitType="UNIT_BUILDER"
for i=0,29 do local t={res=-1,own=-1,imp=-1,feat=-1,dist=-1,ok=true}; PLOTS[i]=t
 t.GetResourceType=function() return t.res end t.GetOwner=function() return t.own end t.GetImprovementType=function() return t.imp end t.GetFeatureType=function() return t.feat end t.GetDistrictType=function() return t.dist end
 t.GetIndex=function() return i end t.GetX=function() return i end t.GetY=function() return 0 end t.GetArea=function() return {GetID=function() return i<20 and 1 or 2 end} end end
Map={GetPlotCount=function() return 30 end,GetPlotByIndex=function(i) return PLOTS[i] end,GetPlot=function(x) return PLOTS[x] end,GetPlotDistance=function(a,b) return math.abs(a-b) end}
ImprovementBuilder={CanHaveImprovement=function(p) return p.ok end,SetImprovementType=function(p,m,o) assert(p.own==o) p.imp=m MINES=MINES+1 end}
UnitManager={MoveUnit=function(u,x) MOVED[#MOVED+1]=u.id u.x=u.x+math.max(-2,math.min(2,x-u.x)) end,Kill=function(u) for i,v in ipairs(UNITS[u.p]) do if v==u then table.remove(UNITS[u.p],i) end end end}
ID=0 function Unit(p,t,x,owner) ID=ID+1 local u={id=ID,p=p,x=x or 0} u.GetType=function() return t end u.GetOriginalOwner=function() return owner or p end u.GetID=function() return u.id end u.GetX=function() return u.x end u.GetY=function() return 0 end table.insert(UNITS[p],u) return u end
function Coal(x,o) PLOTS[x].res=7 PLOTS[x].own=o or 1 end
Game={GetProperty=function(_,k) return P[k] end,SetProperty=function(_,k,v) P[k]=v end,GetCurrentGameTurn=function() return NOW end}; PlayerManager={GetAliveMajorIDs=function() return {0,1,2} end}; Players={}; PlayerConfigurations={}
for i=0,2 do PlayerConfigurations[i]={GetCivilizationTypeName=function() return "CIVILIZATION_"..CIVS[i] end}
 Players[i]={IsHuman=function() return HUMAN[i] or false end,GetTechs=function() return {HasTech=function(_,t) return TECH[t] or false end} end,GetCities=function() return {GetCount=function() return CITIES[i] end} end,
 GetUnits=function() return {Members=function() local l,k={unpack(UNITS[i])},0 return function() k=k+1 if l[k] then return k,l[k] end end end} end} end
GameEvents={PlayerTurnStartComplete={Add=function(f) TURN=function(t) NOW=t for i=0,3 do f(i) end end end},RATL_NeedsSubmarines={Add=function(f) SUBS=f end}}; print=function(...) local t=table.concat({...}," "); if not QUIET then assert(not t:find("ERROR"),t) end LAST=t end
'''
tests = {
 'no submarines before the technology': 'assert(SUBS(0)==false) TECH.T_SUB=true assert(SUBS(0)==true)',
 'four submarines are enough': 'TECH.T_SUB=true for i=1,3 do Unit(0,"SUB") end assert(SUBS(0)==true) Unit(0,"SUB") assert(SUBS(0)==false)',
 'submarines for Germany only': 'TECH.T_SUB=true assert(SUBS(1)==false and SUBS(2)==false)',
 'an error is reported and counts as no': 'QUIET=true TECH=nil assert(SUBS(0)==false and LAST:find("RATL_ERROR"))',
 'the nearest builder walks to the coal and is used up': 'TECH.T_COAL=true Coal(8) Unit(1,"BUILDER",1) Unit(1,"BUILDER",4) for t=1,2 do TURN(t) end assert(MINES==0) TURN(3) assert(MINES==1 and PLOTS[8].imp==5 and #UNITS[1]==1 and UNITS[1][1].id==1) TURN(4) assert(#MOVED==2)',
 'once a turn': 'TECH.T_COAL=true Coal(8) Unit(1,"BUILDER",1) TURN(1) TURN(1) assert(#MOVED==1)',
 'only one mine, also when it is pillaged or something else': 'TECH.T_COAL=true Coal(8) Coal(3) PLOTS[3].imp=9 Unit(1,"BUILDER",8) TURN(1) assert(MINES==0 and #MOVED==0)',
 'a person keeps his builders': 'TECH.T_COAL=true HUMAN[1]=true Coal(8) Unit(1,"BUILDER",8) TURN(1) assert(MINES==0 and #MOVED==0)',
 'not before coal is known': 'Coal(8) Unit(1,"BUILDER",8) TURN(1) assert(MINES==0)',
 'other countries are left alone': 'TECH.T_COAL=true Coal(8,2) Unit(2,"BUILDER",8) Coal(9,0) Unit(0,"BUILDER",9) TURN(1) assert(MINES==0 and #MOVED==0)',
 'not over the sea, too far, in a forest, under a district or where no mine can stand': 'TECH.T_COAL=true Coal(22) Unit(1,"BUILDER",19) Unit(1,"BUILDER",0) Coal(12) Coal(5) PLOTS[5].feat=1 Coal(6) PLOTS[6].dist=1 Coal(7) PLOTS[7].ok=false table.remove(UNITS[1],1) TURN(1) assert(MINES==0 and #MOVED==0)',
 'coal on land of another country': 'TECH.T_COAL=true Coal(8,2) Unit(1,"BUILDER",8) TURN(1) assert(MINES==0)',
 'only builders': 'TECH.T_COAL=true Coal(8) Unit(1,"INF",8) TURN(1) assert(MINES==0 and #MOVED==0)'}
for name, code in tests.items():
    s = L.luaL_newstate(); L.luaL_openlibs(s); r = L.luaL_loadstring(s, '\n'.join((stub, 'do '+src+'\nend', code)).encode()) or L.lua_pcall(s, 0, 0, 0)
    print('FAIL ' if r else 'ok   ', name, L.lua_tolstring(s, -1, None) if r else '')
    if r: bad.append(name)
print('PROBLEMS' if bad else 'ALL CHECKS PASSED', *bad, sep='\n'); sys.exit(bool(bad))
