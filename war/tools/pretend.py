"""A pretend world with the map's real starting cities, for the tests of the parts. Import it from a check: `import pretend`.
run(code, ...) plays Lua in a fresh state and returns (error or None, what the code returned). many([...]) runs several at once.
In Lua: S, world, T, turn(n), take(new,x,y), kill(a,b,n), cmd(p,{Do=..}), begin(a,b), say(n) news of code n, eq(a,b,what), votes(p,w,key,n), only("crisis",...) switches parts on.
Set POWER[p], GOLD[p], PRICE, HUM[p], TEAM[p], FRIEND["a:b"], ALLY["a:b"], REFUSE (the game says no to every war), NOGIFT (and to every handover). Countries by name: GER, ITA, FRA, ..."""
import ctypes, os, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); SCRIPTS = os.path.join(HERE, '..', 'ReliveWar', 'Scripts')
def _lua(path):
    L = ctypes.CDLL(path); vp, ci = ctypes.c_void_p, ctypes.c_int
    L.luaL_newstate.restype = vp; L.lua_tolstring.restype = ctypes.c_char_p
    for f, a in (('luaL_openlibs', [vp]), ('luaL_loadstring', [vp, ctypes.c_char_p]), ('lua_pcall', [vp, ci, ci, ci]), ('lua_tolstring', [vp, ci, vp]), ('lua_close', [vp])): getattr(L, f).argtypes = a
    return L
L = _lua(sys.argv[1])
read = lambda f: open(os.path.join(SCRIPTS, f), encoding='utf-8').read()
RULES = '\n'.join('do ' + read('ReliveWar%s.lua' % f) + '\nend' for f in ('Rules', 'Crisis', 'Home'))
WORLD = r'''
T=0 NAMES={[0]="GERMANY","ROME","FRANCE","ENGLAND","RWW_POLAND","RUSSIA","RWW_AUSTRIA_HUNGARY","OTTOMAN","SPAIN","NORWAY","RWW_FINLAND","AMERICA"} LAST=11
GER,ITA,FRA,BRI,POL,RUS,AUS,OTT,SPA,NOR,FIN,USA=0,1,2,3,4,5,6,7,8,9,10,11
TEAM={} for p=0,LAST do TEAM[p]=p+20 end TEAM[ITA]=TEAM[GER] HUM={[GER]=true,[ITA]=true} DEAD={} POWER={} GOLD={} for p=0,LAST do POWER[p]=100 GOLD[p]=300 end PRICE=200 FRIEND={} ALLY={} UNMET={}
C={} local function add(p,...) for i,c in ipairs({...}) do C[#C+1]={p=p,x=c[1],y=c[2],cap=i==1} end end
add(GER,{92,54},{88,57},{89,45}) add(ITA,{89,30},{86,40},{92,26}) add(FRA,{79,48},{78,36},{69,23}) add(BRI,{75,57},{72,61},{117,6}) add(POL,{104,50},{101,46}) add(RUS,{110,67},{123,58},{117,40})
add(AUS,{95,42},{100,40},{92,37}) add(OTT,{114,28},{111,21},{129,11}) add(SPA,{63,34},{67,31}) add(NOR,{92,69},{87,70}) add(FIN,{106,71},{107,78}) add(USA,{17,31},{21,35},{6,36})
function at(x,y) for _,c in ipairs(C) do if c.x==x and c.y==y then return c end end end
local function cube(x,y) local q=x-math.floor(y/2) return q,y,-q-y end
local function both(t,a,b) return t[a..":"..b] or t[b..":"..a] or false end
world={Turn=function() return T end,Majors=function() local o={} for p=0,LAST do if not DEAD[p] then o[#o+1]=p end end return o end,Team=function(p) return TEAM[p] end,
 Human=function(p) return HUM[p] or false end,Alive=function(p) return not DEAD[p] end,Civ=function(p) return "CIVILIZATION_"..NAMES[p] end,
 Distance=function(a,b,c,d) local q,r,s=cube(a,b) local q2,r2,s2=cube(c,d) return math.max(math.abs(q-q2),math.abs(r-r2),math.abs(s-s2)) end,
 CityOwner=function(x,y) local c=at(x,y) return c and c.p end,Capital=function(p) local any for _,c in ipairs(C) do if c.p==p then any=any or c if c.cap then any=c break end end end return any and any.x..":"..any.y end,
 Cities=function(p) local o={} for _,c in ipairs(C) do if c.p==p then o[#o+1]={x=c.x,y=c.y} end end table.sort(o,function(a,b) if a.x~=b.x then return a.x<b.x end return a.y<b.y end) return o end,
 Gold=function(p) return GOLD[p] end,Met=function(a,b) return not both(UNMET,a,b) end,Friends=function(a,b) return both(FRIEND,a,b) or both(ALLY,a,b) end,Allied=function(a,b) return both(ALLY,a,b) end,ClaimPrice=function() return PRICE end,Strength=function(p) return POWER[p] end}
S=War.New() function only(...) S.on={} for _,p in ipairs({...}) do S.on[p]=true end end only("crisis","home","ambition","revenge")
function eq(a,b,what) if a~=b then error((what or "").." is "..tostring(a)..", expected "..tostring(b),2) end end
-- Whatever is saved must be whole numbers and must come back the same.
local function whole(v,path) if type(v)=="number" then assert(v==math.floor(v),"a fraction in the state: "..path) elseif type(v)=="table" then for k,x in pairs(v) do whole(k,path..".key") whole(x,path.."."..tostring(k)) end end end
function check() whole(S,"S") local t=War.Pack(S) S=War.Unpack(t) assert(War.Pack(S)==t) return t end
-- World tension in halves: heat(s) reads it, hot(n) makes all of it the fault of one country (Germany, if no other is named).
function heat(s) local n=0 for _,v in pairs((s or S).score) do n=n+v end return n end
function hot(n,p,s) s=s or S s.score={[p or 0]=n>0 and n or nil} end
ACTS={}
function begin(a,b,joined) return War.Begin(S,world,a,b,joined) end
function run(acts) for _,a in ipairs(acts or {}) do a.t=T ACTS[#ACTS+1]=a
 local foe=a.against if a.team then foe=War.Members(world,a.team)[1] end
 if (a.act=="ATTACK" or a.act=="JOIN" or a.act=="HELP") then if foe and not REFUSE and not War.Between(S,world,a.by,foe) then War.Begin(S,world,a.by,foe,a.act=="JOIN",a.act=="HELP" and War.Get(S,a.war) or nil,a.promise) end
 elseif a.act=="GIVE" then at(a.x,a.y).p=a.to
 elseif a.act=="CEDE" then if not NOGIFT then at(a.x,a.y).p=a.to War.Ceded(S,world,a.to,a.from,a.x,a.y) end
 elseif a.act=="CHARGE" then assert(GOLD[a.from]>=a.amount,"charged more than there is") GOLD[a.from]=GOLD[a.from]-a.amount elseif a.act=="PAY" or a.act=="SPOILS" then GOLD[a.to]=GOLD[a.to]+a.amount
 elseif a.act=="GOLD" then local n=math.min(a.amount,GOLD[a.from]) GOLD[a.from]=GOLD[a.from]-n GOLD[a.to]=GOLD[a.to]+n end end end
function turn(n) for i=1,n or 1 do T=T+1 run(War.Turn(S,world)) War.Returned(S,world) check() end end
function cmd(p,k) local c=assert(War.Commands[k.Do],"no command "..tostring(k.Do)) if not War.On(S,c.part) then return false end local before=War.Pack(S) local ok,acts=c.f(S,world,p,k) if not ok then S=War.Unpack(before) return false end run(acts) check() return true end
function take(new,x,y) local c=at(x,y) local old=c.p c.p=new War.CityTaken(S,world,new,old,x,y) end
function kill(a,b,n) for i=1,n or 1 do War.Kill(S,world,a,b) end end
function votes(p,w,k,n) for i=1,n do if not War.Vote(S,world,p,w,k,true) then return i-1 end end return n end
function find(act,f) for _,a in ipairs(ACTS) do local ok=a.act==act for k,v in pairs(f or {}) do ok=ok and a[k]==v end if ok then return a end end end
function say(code) for _,n in ipairs(S.news or {}) do if n.result==code then return n end end end
turn()
'''
def run(*parts):
    s = L.luaL_newstate(); L.luaL_openlibs(s)
    r = L.luaL_loadstring(s, '\n'.join((RULES, WORLD) + parts).encode()) or L.lua_pcall(s, 0, 1, 0)
    out = (L.lua_tolstring(s, -1, None) or b'').decode(); L.lua_close(s)
    return (out or 'error') if r else None, '' if r else out
def many(jobs):
    with ThreadPoolExecutor(6) as pool: return list(pool.map(lambda j: run(*j), jobs))
def report(tests):
    """tests: {name: Lua code}. Prints one line for each and returns the number that failed."""
    bad = 0
    for name, (err, _) in zip(tests, many([(c,) for c in tests.values()])): bad += bool(err); print('FAIL ' if err else 'ok   ', name, err or '')
    return bad
