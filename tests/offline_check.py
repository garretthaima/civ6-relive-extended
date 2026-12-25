"""Checks the test add-on without starting Civ 6.
usage: python -I offline_check.py <copy of DebugGameplay.sqlite> <copy of DebugConfiguration.sqlite> <64-bit lua51.dll>"""
import ctypes, os, shutil, sqlite3, sys, tempfile, xml.dom.minidom
here = os.path.dirname(os.path.abspath(__file__)); mod = os.path.join(here, 'Relive1911Tests')
rd = lambda p: open(os.path.join(mod, p), encoding='utf-8').read()

d = xml.dom.minidom.parseString(rd('Relive1911Tests.modinfo')); xml.dom.minidom.parseString(rd('UI/TestsUI.xml'))
files = {f.firstChild.data for f in d.getElementsByTagName('File')}
assert all(os.path.isfile(os.path.join(mod, f)) for f in files); print('manifest: ok,', len(files), 'files')

tmp = tempfile.mkdtemp()
for src, sql, show in ((sys.argv[1], 'Data/Calendar.sql', ("select distinct Year from StartEras", "select * from GameSpeed_Turns")),
                       (sys.argv[2], 'Config/Calendar.sql', ("select Value from DomainValues where Domain='StandardCalendars'", "select DefaultValue from Parameters where ParameterId='GameCalendar'"))):
    p = shutil.copy(src, tmp); c = sqlite3.connect(p); c.execute('pragma foreign_keys=on'); c.executescript(rd(sql))
    print(sql, [c.execute(q).fetchall() for q in show], 'broken links:', len([r for r in c.execute('pragma foreign_key_check') if r[0] in ('GameSpeed_Turns', 'StartEras')])); c.close()
shutil.rmtree(tmp)
n = 415; print('turn 416 =', 1911 + n // 12, 'month', n % 12 + 1)

STUB = r'''
local turn, props, allied, cities, leaders = 1, {}, {}, {}, {}
for i=0,5 do cities[i]={"a"..i,"b"..i}; leaders[i]="LEADER_"..i end
local function key(a,b) return math.min(a,b)..","..math.max(a,b) end
Players, PlayerConfigurations = {}, {}
for i=0,5 do
 Players[i]={IsHuman=function() return i==0 end,
  GetCities=function() return {Members=function() return ipairs(cities[i]) end} end,
  GetDiplomacy=function() return {SetHasMet=function() end, SetHasAllied=function(_,o,v) allied[key(i,o)]=v end,
   SetPermanentAlliance=function(_,o) allied[key(i,o)]=true end, HasAllied=function(_,o) return allied[key(i,o)]==true end,
   IsAtWarWith=function() return false end} end}
 PlayerConfigurations[i]={GetCivilizationTypeName=function() return "CIV_"..i end, GetLeaderTypeName=function() return leaders[i] end,
  SetLeaderTypeName=function(_,l) leaders[i]=l end}
end
PlayerManager={GetAliveMajorIDs=function() return {0,1,2,3,4,5} end}
CityTransferTypes={BY_GIFT=1}
CityManager={TransferCity=function(c,to) for i=0,5 do for k,v in ipairs(cities[i]) do if v==c then table.remove(cities[i],k); table.insert(cities[to],c) return true end end end end}
Game={SetProperty=function(_,k,v) props[k]=v end, GetProperty=function(_,k) return props[k] end, GetCurrentGameTurn=function() return turn end}
GameConfiguration={GetStartTurn=function() return 1 end, GetCalendarType=function() return 0 end, GetGameSpeedType=function() return 0 end}
Calendar={MakeYearStr=function(t) return "Y"..(1911+math.floor((t-1)/12)) end, MakeDateStr=function(t) return "M"..((t-1)%12+1) end}
GameInfo={CivilizationLeaders=function() local r={{CivilizationType="CIVILIZATION_RWW_USSR",LeaderType="LEADER_USSR"}}; local i=0; return function() i=i+1 return r[i] end end}
local function ev() local h={} return {Add=function(f) h[#h+1]=f end, fire=function(...) for _,f in ipairs(h) do f(...) end end} end
GameEvents={OnGameTurnStarted=ev()}; LuaEvents={NewGameInitialized=ev()}; Events={LoadScreenClose=ev(),TurnBegin=ev()}
OUT={}; print=function(s) OUT[#OUT+1]=s end
'''
DRIVE = r'''
LuaEvents.NewGameInitialized.fire(); Events.LoadScreenClose.fire()
for t=2,7 do GameEvents.OnGameTurnStarted.fire(t); Events.TurnBegin.fire(t) end
return table.concat(OUT,"\n")
'''
L = ctypes.CDLL(sys.argv[3])
L.luaL_newstate.restype = ctypes.c_void_p
L.lua_tolstring.restype = ctypes.c_char_p
for f, a in (('luaL_openlibs', [ctypes.c_void_p]), ('luaL_loadstring', [ctypes.c_void_p, ctypes.c_char_p]),
             ('lua_pcall', [ctypes.c_void_p] + [ctypes.c_int] * 3), ('lua_tolstring', [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p])):
    getattr(L, f).argtypes = a
s = L.luaL_newstate(); L.luaL_openlibs(s)
for name, code in (('stub', STUB), ('Tests.lua', rd('Scripts/Tests.lua')), ('TestsUI.lua', rd('UI/TestsUI.lua')), ('drive', DRIVE)):
    if L.luaL_loadstring(s, code.encode()) or L.lua_pcall(s, 0, 1, 0): sys.exit(f'{name}: {L.lua_tolstring(s, -1, None).decode()}')
out = L.lua_tolstring(s, -1, None).decode(); print(out)
assert 'FAILED' not in out and 'SKIPPED' not in out and 'cities=0,' in out
print('ALL OFFLINE CHECKS PASSED')
