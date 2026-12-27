"""python -I war/tools/check_test.py <64-bit lua51.dll>: plays the war test against a pretend game, also with each call failing."""
import ctypes, os, re, sys, xml.etree.ElementTree as ET
L = ctypes.CDLL(sys.argv[1]); vp = ctypes.c_void_p; ci = ctypes.c_int; L.luaL_newstate.restype = vp; L.lua_tolstring.restype = ctypes.c_char_p
for f, a in (('luaL_openlibs', [vp]), ('luaL_loadstring', [vp, ctypes.c_char_p]), ('lua_pcall', [vp, ci, ci, ci]), ('lua_tolstring', [vp, ci, vp]), ('lua_close', [vp])): getattr(L, f).argtypes = a
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'war-test')
read = lambda *p: open(os.path.join(ROOT, *p), encoding='utf-8').read()
STUB = r'''
CIVS={[0]="CIVILIZATION_GERMANY","CIVILIZATION_ROME","CIVILIZATION_FRANCE","CIVILIZATION_SPAIN","CIVILIZATION_ENGLAND","CIVILIZATION_NORWAY","CIVILIZATION_AMERICA","CIVILIZATION_RUSSIA"}
COUNT=COUNT or 8; TURN=1; LOG={}; PROP={}; W={}; NEVER={}; SINCE={}; NEXT=100; UNITS={}; CITIES={}; OPS={}; DEALS={}
local function key(a,b) return math.min(a,b)*100+math.max(a,b) end
function print(s) table.insert(LOG,s) end
GameConfiguration={GetStartTurn=function() return 1 end}
Game={GetCurrentGameTurn=function() return TURN end,GetLocalPlayer=function() return 0 end,GetProperty=function(_,k) return PROP[k] end,SetProperty=function(_,k,v) PROP[k]=v end}
WarTypes={FORMAL_WAR=1}; CityTransferTypes={BY_GIFT=7}
local function event() return setmetatable({},{__index=function(t,k) local e={f={}}; e.Add=function(f) table.insert(e.f,f) end; rawset(t,k,e); return e end}) end
GameEvents=event(); Events=event(); LuaEvents=event()
function fire(e,...) for _,f in ipairs(e.f) do f(...) end end
local function iter(list) local i=0; return function() i=i+1; if list[i] then return i,list[i] end end end
local function city(owner,x,y) NEXT=NEXT+1; local c={owner=owner,x=x,y=y,id=NEXT,people=5,b=3}
 function c:GetX() return self.x end function c:GetY() return self.y end function c:GetID() return self.id end function c:GetName() return "LOC_"..self.id end
 function c:GetOwner() return self.owner end function c:GetPopulation() return self.people end
 function c:GetBuildings() return {HasBuilding=function(_,i) return i<c.b end} end  -- as in the real game, c:GetDistricts() has no Members in a script

 table.insert(CITIES,c); return c end
for i=0,COUNT-1 do city(i,i*8,10); if not ONECITY then city(i,i*8+3,10) end end
Players={}; PlayerConfigurations={}; PlayersVisibility={}
local function mine(list,i) local o={} for _,c in ipairs(list) do if c.owner==i then table.insert(o,c) end end return o end
for i=0,COUNT-1 do
 PlayerConfigurations[i]={GetCivilizationTypeName=function() return CIVS[i] end}; PlayersVisibility[i]={RevealAllPlots=function() REVEALED=i end}
 local d={IsAtWarWith=function(_,o) return W[key(i,o)] or false end,
  DeclareWarOn=function(_,o,t,f) assert(t==1 and f==true); if NOREWAR and SINCE[key(i,o)] then return end W[key(i,o)]=true; SINCE[key(i,o)]=TURN end,
  NeverMakePeaceWith=function(_,o,v) if NOBLOCK then return end if v==false then if LIFT then NEVER[key(i,o)]=nil end else NEVER[key(i,o)]=true end end,
  CanMakePeaceWith=function(_,o) return W[key(i,o)] and not NEVER[key(i,o)] and TURN-SINCE[key(i,o)]>=10 or false end,
  MakePeaceWith=function(_,o) if STUBBORN and NEVER[key(i,o)] then return end W[key(i,o)]=false end}
 Players[i]={IsHuman=function() return i==0 end,GetTeam=function() return i end,GetDiplomacy=function() return d end,
  GetCities=function() local l=mine(CITIES,i); return {Members=function() return iter(l) end,GetCount=function() return #l end,GetCapitalCity=function() return l[1] end} end,
  GetUnits=function() local l=mine(UNITS,i); return {Members=function() return iter(l) end,FindID=function(_,id) for _,u in ipairs(l) do if u.id==id then return u end end end} end,
  GetAi_Military=function() return {StartScriptedOperationWithTargetAndRally=function(_,n,o,t,r) assert(n:find("Attack Enemy City") and W[key(i,o)] and CURRENT==i,"order out of turn"); if NOOP then return -1 end; OPS={n=n,t=t}; return 1 end,
   AddUnitToScriptedOperation=function(_,op,id) assert(op==1); for _,u in ipairs(UNITS) do if u.id==id then u.goal=OPS.t end end end} end}
end
PlayerManager={GetAliveMajorIDs=function() local o={} for i=0,COUNT-1 do o[i+1]=i end return o end}
UnitManager={InitUnitValidAdjacentHex=function(p,k,x,y,n) assert(n==1); NEXT=NEXT+1; table.insert(UNITS,{owner=p,x=x,y=y,id=NEXT,GetX=function(s) return s.x end,GetY=function(s) return s.y end,GetID=function(s) return s.id end}) end}
Map={GetPlotDistance=function(a,b,c,d) return math.max(math.abs(a-c),math.abs(b-d)) end,GetPlotCount=function() return 40 end,GetPlotByIndex=function(i) return {GetOwner=function() return i%10 end,GetX=function() return 5 end,GetY=function() return 5 end,GetDistrictType=function() return i<20 and 1 or -1 end} end,
 GetPlot=function(x,y) return {GetIndex=function() return y*1000+x end,GetArea=function() return {GetID=function() return SEA and x or 1 end} end} end}
CityManager={GetCityAt=function(x,y) for _,c in ipairs(CITIES) do if c.x==x and c.y==y then return c end end end,
 TransferCity=function(c,to,how) assert(how==7 and type(to)=="number" and c.owner~=to); if NOGIFT then error("no such call") end NEXT=NEXT+1; c.owner=to; c.id=NEXT; if LOSS then c.b=1 end end,TransferCityToFreeCities=function() end}
GameInfo={Buildings=function() local i=-1; return function() i=i+1; if i<9 then return {Index=i} end end end}
-- the screen's side
Controls=setmetatable({},{__index=function(t,k) local c={SetText=function() end,RegisterCallback=function(s,_,f) s.click=f end}; rawset(t,k,c); return c end}); Mouse={eLClick=1}
UserConfiguration={SetValue=function() end}; PlayerOperations={EXECUTE_SCRIPT=9}; ContextPtr={SetHide=function(_,v) AWAKE=not v end,SetUpdate=function(_,f) UPDATE=f end,ClearUpdate=function() UPDATE=nil end}
AutoplayManager={SetTurns=function(n) AUTO=n end,SetReturnAsPlayer=function() end,SetObserveAsPlayer=function() end,SetActive=function(v) ACTIVE=v end}
UI={RequestPlayerOperation=function(p,o,t) assert(p==0 and o==9); QUEUE={p,t} end}
function deliver() if QUEUE and not DROP then local p,t=QUEUE[1],QUEUE[2]; if GARBLE then t.Number="7" end QUEUE=nil; fire(GameEvents[t.OnStart],p,t) end end
'''
RUN = r'''
fire(Events.LoadScreenClose); deliver(); for i=1,40 do if UPDATE and AWAKE then UPDATE(0.5) deliver() end end; assert(ACTIVE and AUTO==34)
for t=2,36 do TURN=t; fire(GameEvents.OnGameTurnStarted,t)
 for p=0,COUNT-1 do CURRENT=p; fire(GameEvents.PlayerTurnStartComplete,p) end; CURRENT=nil
 for _,u in ipairs(UNITS) do if u.goal and not STAY then local gx=u.goal%1000; if u.x~=gx then u.x=u.x+(gx>u.x and 1 or -1) end end end end
RES={}; for _,l in ipairs(LOG) do local n,v=l:match("SUMMARY|([^|]+)|(%u[%u ]*)$"); if n then RES[n:match("^%S+")]=v end end
ERR=0; for _,l in ipairs(LOG) do if l:find("|ERROR|") then ERR=ERR+1; LASTERR=l end end
function want(t) for k,v in pairs(t) do assert(RES[k]==v,k.." is "..tostring(RES[k])..", expected "..v) end end
'''
ALL = "{['1']='PASS',['2a']='PASS',['2b']='FAIL',['2c']='PASS',['2d']='INFO',['2e']='PASS',['3a']='PASS',['3b']='PASS',['3c']='PASS',['4']='PASS'}"
tests = {
 'everything works': ('', f"want({ALL}) assert(ERR==0,LASTERR)"),
 'same game twice gives the same log': ('', 'SAME=table.concat(LOG,"\\n")'),
 'the block can be lifted by a call': ('LIFT=true', "want{['2a']='PASS',['2b']='PASS'} assert(ERR==0)"),
 'the block does nothing': ('NOBLOCK=true', "want{['2a']='FAIL',['2b']='UNCLEAR'}"),
 'script peace is refused too': ('STUBBORN=true', "want{['2c']='FAIL'}"),
 'a new war straight after peace is refused': ('NOREWAR=true', "want{['2d']='UNCLEAR',['2e']='FAIL'}"),
 'units ignore the order': ('STAY=true', "want{['1']='FAIL',['2a']='PASS'} assert(REVEALED)"),
 'the operation is refused': ('NOOP=true', "want{['1']='FAIL'}"),
 'handing over fails': ('NOGIFT=true', "want{['3a']='FAIL',['3b']='SKIPPED',['3c']='FAIL',['2c']='PASS'} assert(ERR>0)"),
 'handing over loses buildings': ('LOSS=true', "want{['3a']='PARTIAL'}"),
 'the choice never arrives': ('DROP=true', "want{['4']='NO ANSWER',['1']='PASS'}"),
 'the choice arrives changed': ('GARBLE=true', "want{['4']='FAIL'}"),
 'too few countries': ('COUNT=4', "want{['1']='PASS',['2a']='SKIPPED',['3a']='SKIPPED',['3c']='SKIPPED'} assert(ERR==0,LASTERR)"),
 'no land link': ('SEA=true', "want{['1']='SKIPPED',['3a']='PASS'} assert(ERR==0,LASTERR)"),
 'countries with one city': ('ONECITY=true', "want{['3a']='SKIPPED'} assert(ERR==0,LASTERR)"),
 'the button gives the human a city': ('', 'local n=#Players[0]:GetCities():GetCapitalCity():GetName() Controls.GiftButton.click() deliver() assert(Players[0]:GetCities():GetCount()==3) assert(ERR==0)'),
}
bad = 0; src, ui = read('Scripts', 'ReliveWarTest.lua'), read('UI', 'ReliveWarTestPanel.lua')
def play(before, after):
    s = L.luaL_newstate(); L.luaL_openlibs(s)
    r = L.luaL_loadstring(s, '\n'.join((before, STUB, 'do ' + src + '\nend do ' + ui + '\nend', RUN, after, 'return table.concat(LOG,"\\n")')).encode()) or L.lua_pcall(s, 0, 1, 0)
    out = (L.lua_tolstring(s, -1, None) or b'?').decode(); L.lua_close(s); return r, out
for name, (before, after) in tests.items():
    r, out = play(before, after)
    if name.startswith('same game'): r = r or play(before, after)[1] != out
    print('FAIL ' if r else 'ok   ', name, out[-300:] if r else ''); bad += bool(r)
mod = ET.fromstring(read('ReliveWarTest.modinfo')); panel = ET.fromstring(read('UI', 'ReliveWarTestPanel.xml'))
listed = {f.text for f in mod.find('Files')}; used = {f.text for a in mod.find('InGameActions') for f in a.findall('File')}
disk = {os.path.relpath(os.path.join(d, f), ROOT).replace(os.sep, '/') for d, _, fs in os.walk(ROOT) for f in fs} - {'ReliveWarTest.modinfo'}
ids = {e.get('ID') for e in panel.iter()}
for name, ok in {'the modinfo lists exactly the files that exist': listed == disk and used <= listed, 'every control the screen uses exists': set(re.findall(r'Controls\.(\w+)', ui)) <= ids}.items():
    print('ok   ' if ok else 'FAIL ', name); bad += not ok
print('PROBLEMS' if bad else 'ALL CHECKS PASSED'); sys.exit(bool(bad))
