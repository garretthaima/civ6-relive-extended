"""python -I tools/check_entry.py <64-bit lua51.dll>: plays ReliveAtlanticEntry.lua against a pretend game."""
import ctypes, sys, os
L = ctypes.CDLL(sys.argv[1]); vp = ctypes.c_void_p; ci = ctypes.c_int; L.luaL_newstate.restype = vp; L.lua_tolstring.restype = ctypes.c_char_p
for f, a in (('luaL_openlibs', [vp]), ('luaL_loadstring', [vp, ctypes.c_char_p]), ('lua_pcall', [vp, ci, ci, ci]), ('lua_tolstring', [vp, ci, vp])): getattr(L, f).argtypes = a
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ReliveAtlantic', 'Scripts', 'ReliveAtlanticEntry.lua'), encoding='utf-8').read()
stub = '''
CIVS={[0]="GERMANY","ROME","ENGLAND","FRANCE","RWW_USSR","AMERICA","OTTOMAN","SPAIN","FINLAND"}; TEAM={[0]=1,1,2,2,5,6,1,7,8}; HUMAN={[0]=true,true}; W={}; P={}; N=0; TURN=nil
local function war(a,b) for x=0,8 do for y=0,8 do if TEAM[x]==TEAM[a] and TEAM[y]==TEAM[b] then W[x*10+y]=true; W[y*10+x]=true end end end end; WAR=war
WarTypes={FORMAL_WAR=1}; Game={GetProperty=function(_,k) return P[k] end,SetProperty=function(_,k,v) P[k]=v end}
Players={}; PlayerConfigurations={}
for i=0,8 do Players[i]={IsHuman=function() return HUMAN[i] or false end,GetTeam=function() return TEAM[i] end,GetDiplomacy=function() return {IsAtWarWith=function(_,o) return W[i*10+o] or false end,
 DeclareWarOn=function(_,o,t,f) assert(t==1 and f==true and TEAM[o]~=TEAM[i]); if REFUSE then return end N=N+1; war(i,o) end} end}; PlayerConfigurations[i]={GetCivilizationTypeName=function() return "CIVILIZATION_"..CIVS[i] end} end
PlayerManager={GetAliveMajorIDs=function() return {0,1,2,3,4,5,6,7,8} end}; MapConfiguration={GetValue=function(k) if k=="MapName" then return "ReliveAtlantic" end return OPT end}
GameEvents={OnGameTurnStarted={Add=function(f) TURN=f end}}; print=function(...) local t=table.concat({...}," "); assert(not t:find("ERROR"),t) end
function at(a,b) return W[a*10+b] or false end
'''
tests = {
 'peace: nobody joins': 'for t=1,99 do TURN(t) end assert(N==0)',
 'war from turn 10: USSR at 25, US at 35, on the whole team, once each': 'for t=1,99 do if t==10 then WAR(0,3) end TURN(t); assert(at(4,0)==(t>=25),t); assert(at(5,1)==(t>=35),t) end assert(N==2 and at(4,6))',
 'a peace in between restarts the count': 'WAR(1,2) for t=1,10 do TURN(t) end W={} TURN(11) WAR(1,2) for t=12,26 do TURN(t) end assert(N==0) TURN(27) assert(N==1)',
 'they may make peace later and stay out': 'WAR(0,2) for t=1,40 do TURN(t) end W={} WAR(0,2) for t=41,99 do TURN(t) end assert(N==2)',
 'a human US decides for itself': 'HUMAN[5]=true WAR(0,2) for t=1,99 do TURN(t) end assert(N==1 and not at(5,0))',
 'USSR on the German team never attacks it': 'TEAM[4]=1 WAR(0,2) for t=1,99 do TURN(t) end assert(N==1 and not at(4,0))',
  'Russia in the place of the USSR joins at 25': 'CIVS[4]="RUSSIA" for t=1,40 do if t==10 then WAR(0,3) end TURN(t); assert(at(4,0)==(t>=25),t) end assert(N==2)',
 'Russia on the Allied team is in from the start': 'CIVS[4]="RUSSIA" TEAM[4]=2 WAR(0,3) assert(at(4,0)) for t=1,40 do TURN(t) end assert(N==1)',
 'a refused declaration is tried again': 'WAR(0,2) REFUSE=true for t=1,20 do TURN(t) end assert(N==0) REFUSE=nil TURN(21) assert(N==1 and at(4,0)) for t=22,24 do TURN(t) end assert(N==1)',
 'without teams both Axis countries at war are targets': 'TEAM[1]=9 TEAM[6]=8 WAR(0,2) WAR(1,2) for t=1,20 do TURN(t) end assert(at(4,0) and at(4,1) and not at(4,6))',
 'an attack on Poland: Britain 5, France 5, Norway 10, USSR 15, US 25 turns later': 'CIVS[7]="RWW_POLAND" CIVS[8]="NORWAY" TEAM[3]=3 for t=1,99 do if t==10 then WAR(0,7) end TURN(t); assert(at(2,0)==(t>=15),t); assert(at(3,1)==(t>=15),t); assert(at(8,0)==(t>=20),t); assert(at(4,0)==(t>=25),t); assert(at(5,0)==(t>=35),t) end assert(N==5)',
 'Britain and France on one team join together': 'CIVS[7]="RWW_POLAND" WAR(0,7) for t=1,6 do TURN(t) end assert(N==1 and at(2,0) and at(3,1))',
 'Free France joins with Britain': 'CIVS[7]="RWW_POLAND" CIVS[3]="RWW_FREE_FRANCE" TEAM[3]=3 WAR(0,7) for t=1,6 do TURN(t); assert(at(3,0)==(t>=6),t) end assert(at(2,0))',
 'an attack on the USSR starts the clock too': 'WAR(0,4) for t=1,30 do TURN(t); assert(at(2,0)==(t>=6),t); assert(at(5,0)==(t>=26),t) end',
 'Spain and Finland are never drawn in': 'WAR(0,2) for t=1,99 do TURN(t) end assert(not at(7,0) and not at(8,0))',
 'a human Britain decides for itself': 'CIVS[7]="RWW_POLAND" TEAM[3]=3 HUMAN[2]=true WAR(0,7) for t=1,99 do TURN(t) end assert(not at(2,0) and at(3,0))',
 'one that made peace before its turn is not drawn back in': 'CIVS[7]="RWW_POLAND" WAR(0,7) WAR(0,2) for t=1,8 do TURN(t) end for x=0,8 do W[70+x]=nil W[x*10+7]=nil end for t=9,99 do TURN(t) end assert(not at(7,0) and N==2)',
 'the war add-on is on: the map brings nobody in': 'P.RWAR_ACTIVE=1 WAR(0,2) for t=1,99 do TURN(t) end assert(N==0)',
 'the war add-on reports only after turn 1: still nobody': 'WAR(0,2) TURN(1) P.RWAR_ACTIVE=1 for t=2,99 do TURN(t) end assert(N==0)',
 'after a full peace the next war has its stages again': 'WAR(0,2) for t=1,40 do TURN(t) end assert(N==2) W={} TURN(41) CIVS[7]="RWW_POLAND" WAR(0,7) for t=42,99 do TURN(t); assert(at(2,0)==(t>=47),t); assert(at(4,0)==(t>=57),t); assert(at(5,0)==(t>=67),t) end assert(N==5)'}
bad = 0
for name, code in [*tests.items(), ('checkbox off: script stays out', 'assert(TURN==nil)'), ('checkbox off (0): script stays out', 'assert(TURN==nil)')]:
    s = L.luaL_newstate(); L.luaL_openlibs(s); opt = 'OPT=false' if name.startswith('checkbox off:') else 'OPT=0' if '(0)' in name else 'OPT=true'
    r = L.luaL_loadstring(s, '\n'.join((stub, opt, 'do '+src+'\nend', code)).encode()) or L.lua_pcall(s, 0, 0, 0)
    print('FAIL ' if r else 'ok   ', name, L.lua_tolstring(s, -1, None) if r else ''); bad += bool(r)
print('PROBLEMS' if bad else 'ALL CHECKS PASSED'); sys.exit(bool(bad))
