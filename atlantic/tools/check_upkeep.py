"""python -I tools/check_upkeep.py <64-bit lua51.dll>: plays ReliveAtlanticUpkeep.lua against a pretend game."""
import ctypes, sys, os
L = ctypes.CDLL(sys.argv[1]); vp = ctypes.c_void_p; ci = ctypes.c_int; L.luaL_newstate.restype = vp; L.lua_tolstring.restype = ctypes.c_char_p
for f, a in (('luaL_openlibs', [vp]), ('luaL_loadstring', [vp, ctypes.c_char_p]), ('lua_pcall', [vp, ci, ci, ci]), ('lua_tolstring', [vp, ci, vp])): getattr(L, f).argtypes = a
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ReliveAtlantic', 'Scripts', 'ReliveAtlanticUpkeep.lua'), encoding='utf-8').read()
stub = '''
CIVS={[0]="GERMANY","RUSSIA","RWW_USSR"}; GOLD={[0]=0,0,0}; P={}; ARMY={[0]={"RIFLE"},{"RIFLE","RIFLE","MILITIA","INF","TANK","GUN"},{"INF"}}; DISC=0; READ=true
local I,A="PROMOTION_CLASS_INFANTRY","PROMOTION_CLASS_ARTILLERY"
GameInfo={Units={RIFLE={PromotionClass=I,Maintenance=1},MILITIA={PromotionClass=I,Maintenance=0},INF={PromotionClass=I,Maintenance=3},TANK={PromotionClass="PROMOTION_CLASS_LIGHT_TANK",Maintenance=4},GUN={PromotionClass=A,Maintenance=2}}}
Game={GetProperty=function(_,k) return P[k] end,SetProperty=function(_,k,v) P[k]=v end}; PlayerManager={GetAliveMajorIDs=function() return {0,1,2} end}; Players={}; PlayerConfigurations={}
for i=0,2 do PlayerConfigurations[i]={GetCivilizationTypeName=function() return "CIVILIZATION_"..CIVS[i] end}
 Players[i]={GetTreasury=function() return {ChangeGoldBalance=function(_,g) GOLD[i]=GOLD[i]+g end,GetMaintDiscountPerUnit=READ and function() return DISC end or nil} end,
 GetUnits=function() return {Members=function() local k=0 return function() k=k+1 local t=ARMY[i][k] if t then return k,{GetType=function() return t end} end end end} end} end
GameEvents={OnGameTurnStarted={Add=function(f) TURN=f end}}; print=function(...) local t=table.concat({...}," "); assert(not t:find("ERROR"),t) LAST=t end
'''
tests = {
 'one gold for each infantry unit that costs something, only for Russia and the USSR': 'TURN(1) assert(GOLD[0]==0 and GOLD[1]==3 and GOLD[2]==1)',
 'every turn, once': 'TURN(1) TURN(2) TURN(2) assert(GOLD[1]==6 and GOLD[2]==2)',
 'Conscription already made riflemen free': 'DISC=1 TURN(1) assert(GOLD[1]==1 and GOLD[2]==1)',
 'a policy that takes more off leaves nothing to give': 'DISC=3 TURN(1) assert(GOLD[1]==0 and GOLD[2]==0)',
 'a policy that makes units dearer gives no more than 1': 'DISC=-2 TURN(1) assert(GOLD[2]==1)',
 'no units, no gold': 'ARMY[1]={} TURN(1) assert(GOLD[1]==0)',
 'the game does not tell the discount': 'for i=0,2 do local f=Players[i].GetTreasury Players[i].GetTreasury=function() local t=f() t.GetMaintDiscountPerUnit=nil return t end end TURN(1) assert(GOLD[1]==3 and LAST:find("not readable"))'}
bad = 0
for name, code in tests.items():
    s = L.luaL_newstate(); L.luaL_openlibs(s); r = L.luaL_loadstring(s, '\n'.join((stub, 'do '+src+'\nend', code)).encode()) or L.lua_pcall(s, 0, 0, 0)
    print('FAIL ' if r else 'ok   ', name, L.lua_tolstring(s, -1, None) if r else ''); bad += bool(r)
print('PROBLEMS' if bad else 'ALL CHECKS PASSED'); sys.exit(bool(bad))
