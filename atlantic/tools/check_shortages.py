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
c.executescript("insert into AiListTypes values ('RATL_Late_PseudoYields'); insert into AiLists (ListType, System) values ('RATL_Late_PseudoYields', 'PseudoYields')")   # Countries.sql makes these; check_leanings.py looks at what is in them
c.executescript(read('Data', 'Shortages.sql'))
if set(q('pragma foreign_key_check')) - fk: bad.append(('broken references', set(q('pragma foreign_key_check')) - fk))
for t in tables:
    if old[t] - set(q(f'select * from {t}')): bad.append((t, 'lost rows'))
if old['Modifiers'] != set(q('select * from Modifiers')) or old['TraitModifiers'] != set(q('select * from TraitModifiers')): bad.append('gives a bonus')
got = q("select s.StrategyType, s.NumConditionsNeeded, l.System, i.Item, i.Favored, i.Value, l.LeaderType, l.AgendaType from Strategies s join Strategy_Priorities p using(StrategyType) join AiLists l using(ListType) join AiFavoredItems i using(ListType) where s.StrategyType like 'STRATEGY_RATL_%' order by 1")
print(*got, sep='\n')
if got != [('STRATEGY_RATL_SUBMARINES', 1, 'UnitPromotionClasses', 'PROMOTION_CLASS_SUBMARINE', 1, 300, None, None)]: bad.append('wishes')
if q("select ListType from Strategy_Priorities where StrategyType='STRATEGY_RATL_LATE_SHIPS' order by 1") != [('RATL_Late_PseudoYields',)]: bad.append('late ships')
for s, h in [('STRATEGY_RATL_SUBMARINES', 'RATL_NeedsSubmarines'), ('STRATEGY_RATL_LATE_SHIPS', 'RATL_WantsShips')]:
    if sorted(q('select ConditionFunction, StringValue, Disqualifier from StrategyConditions where StrategyType=?', s), key=str) != [('Call Lua Function', h, 0), ('Is Not Major', None, 1)]: bad.append((s, 'conditions'))
    if f'GameEvents.{h}.Add(' not in src: bad.append((h, 'missing in the script'))
if not q("select 1 from UnitPromotionClasses where PromotionClassType='PROMOTION_CLASS_SUBMARINE'"): bad.append('unknown wish')
# What the script takes for granted
sub = q("select PrereqTech, PromotionClass, Domain from Units where UnitType='UNIT_GW_SUBMARINE'"); print('submarine:', sub)
own = q("select u.UnitType, u.PrereqTech from Units u where PromotionClass='PROMOTION_CLASS_SUBMARINE' and TraitType in (select TraitType from CivilizationTraits where CivilizationType='CIVILIZATION_GERMANY' union select t.TraitType from LeaderTraits t join CivilizationLeaders using(LeaderType) where CivilizationType='CIVILIZATION_GERMANY')"); print('German submarines:', own)
if not sub or sub[0][0] is None or sub[0][1] != 'PROMOTION_CLASS_SUBMARINE' or any(t != sub[0][0] for _, t in own[:1]): bad.append('submarine technology')
car = q("select u.PrereqTech, u.PromotionClass, u.StrategicResource, x.ResourceMaintenanceType from Units u left join Units_XP2 x using(UnitType) where UnitType in ('UNIT_RWW_CARRIER', 'UNIT_LEX')"); print('carriers:', car)
if len(car) != 2 or car[0] != car[1] or car[0][1] != 'PROMOTION_CLASS_NAVAL_CARRIER': bad.append('carrier technology')
if {(i, r) for i, r in q("select ImprovementType, ResourceType from Improvement_ValidResources")} < {('IMPROVEMENT_'+i, 'RESOURCE_'+r) for i, r in (('MINE', 'IRON'), ('MINE', 'COAL'), ('MINE', 'ALUMINUM'), ('OIL_WELL', 'OIL'))}: bad.append('mines and wells')
if q("select BuildCharges from Units where UnitType='UNIT_BUILDER'")[0][0] < 1: bad.append('coal mines')
for n in 'CIVILIZATION_ENGLAND', 'CIVILIZATION_GERMANY', 'CIVILIZATION_AMERICA':
    if not q('select 1 from Civilizations where CivilizationType=?', n) or n not in src: bad.append(n)

L = ctypes.CDLL(sys.argv[2]); vp = ctypes.c_void_p; ci = ctypes.c_int; L.luaL_newstate.restype = vp; L.lua_tolstring.restype = ctypes.c_char_p
for n, a in (('luaL_openlibs', [vp]), ('luaL_loadstring', [vp, ctypes.c_char_p]), ('lua_pcall', [vp, ci, ci, ci]), ('lua_tolstring', [vp, ci, vp])): getattr(L, n).argtypes = a
# A strip of 30 tiles; tiles 0 to 19 are one island, 20 to 29 another
stub = '''
CIVS={[0]="GERMANY","ENGLAND","FRANCE","AMERICA"}; HUMAN={}; MINOR={}; TECH={}; P={}; UNITS={[0]={},{},{},{}}; PLOTS={}; MOVED={}; DUG=0; NOW=30;
local SEA={DESTROYER=1,SUBMARINE=1,NAVAL_CARRIER=1,MINE=1}
local function U(c) return {PromotionClass="PROMOTION_CLASS_"..c,Domain=SEA[c] and "DOMAIN_SEA" or "DOMAIN_LAND",Combat=c=="MINE" and 0 or 40} end
GameInfo={Units={INF=U("INFANTRY"),SHIP=U("DESTROYER"),SUB=U("SUBMARINE"),MINE=U("MINE"),CV=U("NAVAL_CARRIER"),BUILDER=U("NONE"),UNIT_GW_SUBMARINE={PrereqTech="T_SUB"},UNIT_RWW_CARRIER={PrereqTech="T_CV"}},
 Technologies={},Resources={},Improvements={[5]={Index=5,ImprovementType="IMPROVEMENT_MINE",PrereqTech="T_MINE"},[6]={Index=6,ImprovementType="IMPROVEMENT_OIL_WELL",PrereqTech="T_WELL"},[8]={Index=8,ImprovementType="IMPROVEMENT_COLONY"},[9]={Index=9,ImprovementType="IMPROVEMENT_FARM"}}}
for _,t in ipairs({"T_SUB","T_CV","T_IRON","T_COAL","T_OIL","T_ALUMINUM","T_MINE","T_WELL"}) do GameInfo.Technologies[t]={Index=t} end
RI={IRON=1,COAL=2,OIL=3,ALUMINUM=4} for k,i in pairs(RI) do GameInfo.Resources["RESOURCE_"..k]={Index=i,PrereqTech="T_"..k} end
GameInfo.Improvements.IMPROVEMENT_MINE=GameInfo.Improvements[5] GameInfo.Improvements.IMPROVEMENT_OIL_WELL=GameInfo.Improvements[6]
local V={{"IMPROVEMENT_MINE","IRON"},{"IMPROVEMENT_MINE","COAL"},{"IMPROVEMENT_MINE","ALUMINUM"},{"IMPROVEMENT_OIL_WELL","OIL"},{"IMPROVEMENT_COLONY","IRON"}}
GameInfo.Improvement_ValidResources=function() local i=0 return function() i=i+1 if V[i] then return {ImprovementType=V[i][1],ResourceType="RESOURCE_"..V[i][2]} end end end
GameInfo.Units.BUILDER.UnitType="UNIT_BUILDER"
for i=0,29 do local t={res=-1,own=-1,imp=-1,dist=-1,ok=true,pr={}}; PLOTS[i]=t t.GetProperty=function(_,k) return t.pr[k] end t.SetProperty=function(_,k,v) t.pr[k]=v end
 t.GetResourceType=function() return t.res end t.GetOwner=function() return t.own end t.GetImprovementType=function() return t.imp end t.GetDistrictType=function() return t.dist end
 t.GetIndex=function() return i end t.GetX=function() return i end t.GetY=function() return 0 end t.GetArea=function() return {GetID=function() return i<20 and 1 or 2 end} end end
Map={GetPlotCount=function() return 30 end,GetPlotByIndex=function(i) return PLOTS[i] end,GetPlot=function(x) return PLOTS[x] end,GetPlotDistance=function(a,b) return math.abs(a-b) end}
ImprovementBuilder={CanHaveImprovement=function(p) return p.ok end,SetImprovementType=function(p,m,o) assert(p.own==o and p.imp==-1) p.imp=m DUG=DUG+1 end}
UnitManager={MoveUnit=function(u,x) MOVED[#MOVED+1]=u.id if not u.stuck then u.x=u.x+math.max(-2,math.min(2,x-u.x)) end end,Kill=function(u) for i,v in ipairs(UNITS[u.p]) do if v==u then table.remove(UNITS[u.p],i) end end end}
ID=0 function Unit(p,t,x,f) ID=ID+1 local u={id=ID,p=p,x=x or 0} u.GetType=function() return t end u.GetMilitaryFormation=function() return f or 0 end u.GetID=function() return u.id end u.GetX=function() return u.x end u.GetY=function() return 0 end table.insert(UNITS[p],u) return u end
function Res(k,x,o) PLOTS[x].res=RI[k] PLOTS[x].own=o end function Know(...) for _,t in ipairs({...}) do TECH["T_"..t]=true end end
Game={GetProperty=function(_,k) return P[k] end,SetProperty=function(_,k,v) P[k]=v end,GetCurrentGameTurn=function() return NOW end}; Players={}; PlayerConfigurations={}
for i=0,3 do PlayerConfigurations[i]={GetCivilizationTypeName=function() return "CIVILIZATION_"..CIVS[i] end}
 Players[i]={IsMajor=function() return not MINOR[i] end,IsHuman=function() return HUMAN[i] or false end,GetTechs=function() return {HasTech=function(_,t) return TECH[t] or false end} end,
 GetUnits=function() return {Members=function() local l,k={unpack(UNITS[i])},0 return function() k=k+1 if l[k] then return k,l[k] end end end} end} end
GameEvents={PlayerTurnStartComplete={Add=function(f) TURN=function(t) NOW=t for i=0,4 do f(i) end end end},RATL_NeedsSubmarines={Add=function(f) SUBS=f end},RATL_WantsShips={Add=function(f) SHIPS=f end}}
print=function(...) local t=table.concat({...}," "); if not QUIET then assert(not t:find("ERROR"),t) end LAST=t end
'''
MINE = 'Know("IRON","COAL","OIL","ALUMINUM","MINE","WELL") '
tests = {
 'no submarines before the technology': 'assert(SUBS(0)==false) Know("SUB") assert(SUBS(0)==true)',
 'four submarines are enough': 'Know("SUB") for i=1,3 do Unit(0,"SUB") end assert(SUBS(0)==true) Unit(0,"SUB") assert(SUBS(0)==false)',
 'submarines for Germany only': 'Know("SUB") assert(SUBS(1)==false and SUBS(2)==false and SUBS(3)==false)',
 'a fleet counts as two': 'Know("SUB") Unit(0,"SUB",0,1) Unit(0,"SUB") assert(SUBS(0)==true) Unit(0,"SUB") assert(SUBS(0)==false)',
 'America wants ships while it has too few': 'NOW=60 for i=1,9 do Unit(3,"SHIP") Unit(3,"INF") Unit(3,"MINE") end assert(SHIPS(3)==true) Unit(3,"SHIP") assert(SHIPS(3)==false) NOW=200 for i=1,8 do Unit(3,"SHIP",0,1) end assert(SHIPS(3)==true) Unit(3,"SHIP",0,1) assert(SHIPS(3)==false)',
 'no other country gets that wish': 'NOW=200 assert(SHIPS(0)==false and SHIPS(1)==false and SHIPS(2)==false)',
 'a mine the computer clears is not dug again for 50 turns, another one is': MINE+'Res("COAL",8,1) Unit(1,"BUILDER",8) TURN(1) assert(DUG==1) PLOTS[8].imp=-1 Unit(1,"BUILDER",8) for t=12,50 do TURN(t) end assert(DUG==1 and #MOVED==0) TURN(51) assert(DUG==2) PLOTS[8].imp=-1 Res("COAL",3,1) Unit(1,"BUILDER",3) TURN(62) assert(PLOTS[3].imp==5)',
 'a tile dug lately still counts as in use': MINE+'Res("COAL",8,1) Res("COAL",3,1) Unit(1,"BUILDER",8) TURN(1) Unit(1,"BUILDER",3) TURN(12) assert(DUG==1 and #MOVED==0)',
 'an error is reported and counts as no': 'QUIET=true TECH=nil assert(SUBS(0)==false and LAST:find("RATL_ERROR"))',
 'Britain: the nearest builder walks to the coal and is used up, even the last one': MINE+'Res("COAL",8,1) Unit(1,"BUILDER",4) for t=1,2 do TURN(t) end assert(DUG==0) TURN(3) assert(DUG==1 and PLOTS[8].imp==5 and #UNITS[1]==0)',
 'Britain: coal before iron': MINE+'Res("COAL",8,1) Res("IRON",3,1) Unit(1,"BUILDER",3) Unit(1,"BUILDER",3) for t=1,5 do TURN(t) end assert(PLOTS[8].imp==5 and PLOTS[3].imp==-1)',
 'others keep their last builder': MINE+'Res("IRON",8,0) Unit(0,"BUILDER",8) TURN(1) assert(DUG==0 and #MOVED==0) Unit(0,"BUILDER",0) TURN(2) assert(DUG==1 and #UNITS[0]==1 and UNITS[0][1].id==2)',
 'iron, coal, oil and aluminum in turn, ten turns apart': MINE+'for i,k in ipairs({"ALUMINUM","OIL","COAL","IRON"}) do Res(k,i,2) end for i=1,6 do Unit(2,"BUILDER",i) end local s="" for t=1,60 do local n=DUG TURN(t) if DUG>n then s=s..t..LAST:match("(%u+) at") end end assert(s=="1IRON11COAL21OIL31ALUMINUM",s) assert(PLOTS[2].imp==6 and PLOTS[1].imp==5 and #UNITS[2]==2)',
 'once a turn': MINE+'Res("COAL",8,1) Unit(1,"BUILDER",1) TURN(1) TURN(1) assert(#MOVED==1)',
 'only one of a kind, also when it is pillaged or a colony': MINE+'Res("IRON",8,0) Res("IRON",3,0) PLOTS[3].imp=8 Unit(0,"BUILDER",8) Unit(0,"BUILDER",8) TURN(1) assert(DUG==0 and #MOVED==0)',
 'a farm on one field does not keep the other from being dug, and stays': MINE+'Res("IRON",8,0) Res("IRON",3,0) PLOTS[3].imp=9 Unit(0,"BUILDER",3) Unit(0,"BUILDER",8) TURN(1) assert(PLOTS[8].imp==5 and PLOTS[3].imp==9)',
 'one that cannot get there is let go after a while, then tried again later': MINE+'Res("IRON",8,0) Unit(0,"BUILDER",4).stuck=true Unit(0,"BUILDER",4).stuck=true for t=1,25 do TURN(t) end assert(#MOVED==15 and DUG==0) TURN(26) assert(#MOVED==16)',
 'a person keeps his builders': MINE+'HUMAN[1]=true Res("COAL",8,1) Unit(1,"BUILDER",8) TURN(1) assert(DUG==0 and #MOVED==0)',
 'city-states are left alone': MINE+'MINOR[2]=true Res("IRON",8,2) Unit(2,"BUILDER",8) Unit(2,"BUILDER",8) TURN(1) assert(DUG==0 and #MOVED==0)',
 'not before the resource or the mine is known': 'Know("MINE","WELL") Res("COAL",8,1) Unit(1,"BUILDER",8) TURN(1) assert(DUG==0) TECH={T_COAL=true} TURN(2) assert(DUG==0) Know("MINE") TURN(3) assert(DUG==1)',
 'not over the sea, too far, under a district or where no mine can stand': MINE+'Res("COAL",22,1) Unit(1,"BUILDER",0) Res("COAL",12,1) Res("COAL",6,1) PLOTS[6].dist=1 Res("COAL",7,1) PLOTS[7].ok=false TURN(1) assert(DUG==0 and #MOVED==0)',
 'not on land of another country': MINE+'Res("COAL",8,2) Unit(1,"BUILDER",8) TURN(1) assert(DUG==0)',
 'only builders': MINE+'Res("COAL",8,1) Unit(1,"INF",8) TURN(1) assert(DUG==0 and #MOVED==0)'}
for name, code in tests.items():
    s = L.luaL_newstate(); L.luaL_openlibs(s); r = L.luaL_loadstring(s, '\n'.join((stub, 'do '+src+'\nend', code)).encode()) or L.lua_pcall(s, 0, 0, 0)
    print('FAIL ' if r else 'ok   ', name, L.lua_tolstring(s, -1, None) if r else '')
    if r: bad.append(name)
print('PROBLEMS' if bad else 'ALL CHECKS PASSED', *bad, sep='\n'); sys.exit(bool(bad))
