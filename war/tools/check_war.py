"""python -I war/tools/check_war.py <64-bit lua51.dll>: checks the war rules, and the whole add-on against a pretend game."""
import ctypes, os, sqlite3, sys, xml.etree.ElementTree as ET
L = ctypes.CDLL(sys.argv[1]); vp = ctypes.c_void_p; ci = ctypes.c_int; L.luaL_newstate.restype = vp; L.lua_tolstring.restype = ctypes.c_char_p
for f, a in (('luaL_openlibs', [vp]), ('luaL_loadstring', [vp, ctypes.c_char_p]), ('lua_pcall', [vp, ci, ci, ci]), ('lua_tolstring', [vp, ci, vp]), ('lua_close', [vp])): getattr(L, f).argtypes = a
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ReliveWar')
read = lambda *p: open(os.path.join(ROOT, *p), encoding='utf-8').read()
import re
from concurrent.futures import ThreadPoolExecutor
rules, engine, main = (read('Scripts', f) for f in ('ReliveWarRules.lua', 'ReliveWarEngine.lua', 'ReliveWar.lua')); rules = '\n'.join('do ' + t + '\nend' for t in [rules] + [read('Scripts', 'ReliveWar%s.lua' % f) for f in ('World', 'Crisis', 'Home')])      # each file keeps its private names, as in the game
view, parts_view, panel = (read('UI', f) for f in ('ReliveWarView.lua', 'ReliveWarViewParts.lua', 'ReliveWarPanel.lua'))

# ===== A small world for the rules alone: 0 Germany and 1 Italy (one team), 2 France, 3 Britain, 4 Poland
WORLD = r'''
T=1; TEAM={[0]=1,[1]=1,[2]=2,[3]=3,[4]=4}; HUM={[0]=true,[1]=true}; DEAD={}
NAME={[0]="CIVILIZATION_GERMANY","CIVILIZATION_ROME","CIVILIZATION_FRANCE","CIVILIZATION_ENGLAND","CIVILIZATION_RWW_POLAND"}
C={}; local function add(p,x,y,cap) table.insert(C,{x=x,y=y,p=p,cap=cap}) end
add(0,92,54,true) add(0,89,45) add(1,89,30,true) add(1,86,40) add(2,79,48,true) add(2,84,46) add(2,82,50) add(2,78,36) add(3,75,57,true) add(3,72,61) add(4,104,50,true) add(4,101,46)
function at(x,y) for _,c in ipairs(C) do if c.x==x and c.y==y then return c end end end
world={Turn=function() return T end,Majors=function() local o={} for p=0,4 do if not DEAD[p] then o[#o+1]=p end end return o end,Team=function(p) return TEAM[p] end,
 Human=function(p) return HUM[p] or false end,Alive=function(p) return not DEAD[p] end,Civ=function(p) return NAME[p] end,Distance=function(a,b,c,d) return math.max(math.abs(a-c),math.abs(b-d)) end,
 CityOwner=function(x,y) local c=at(x,y) return c and c.p end,Capital=function(p) for _,c in ipairs(C) do if c.p==p and c.cap then return c.x..":"..c.y end end end,
 Cities=function(p) local o={} for _,c in ipairs(C) do if c.p==p then o[#o+1]={x=c.x,y=c.y} end end return o end}
S=War.New()
-- World tension in halves: heat(s) reads it, hot(n) makes all of it the fault of one country (Germany, if no other is named).
function heat(s) local n=0 for _,v in pairs((s or S).score) do n=n+v end return n end
function hot(n,p,s) s=s or S s.score={[p or 0]=n>0 and n or nil} end
function take(new,x,y) local c=at(x,y); local old=c.p; c.p=new; War.CityTaken(S,world,new,old,x,y) end
function kill(a,b,n) for i=1,n do War.Kill(S,world,a,b) end end
ACTS={}; function turn(n) for i=1,n or 1 do T=T+1; for _,a in ipairs(War.Turn(S,world)) do a.t=T; ACTS[#ACTS+1]=a; if a.act=="GIVE" then at(a.x,a.y).p=a.to end end end end
function find(act,key) for _,a in ipairs(ACTS) do if a.act==act and (key==nil or a.key==key) then return a end end end
function eq(a,b,what) if a~=b then error((what or "").." is "..tostring(a)..", expected "..tostring(b),2) end end
function votes(p,w,k,n) for i=1,n do if not War.Vote(S,world,p,w,k,true) then return i-1 end end return n end
turn()      -- so that the capitals are known
'''
EXAMPLE = r'''
w=War.Begin(S,world,0,2); w.goals={}
eq(War.AddGoal(S,world,0,1,"CITY",2,84,46),true) eq(War.AddGoal(S,world,0,1,"CITY",2,82,50),true) eq(War.AddGoal(S,world,0,1,"UNITS",2),true)
turn(3) eq(w.points[2],16,"France's points for the goals")
take(0,84,46) take(0,82,50) kill(0,2,6) kill(2,0,7) turn(8)
HUM[2]=true eq(War.Ask(S,world,0,1),true) eq(War.Answer(S,world,2,1,true),true) eq(w.conference,nil) turn()
eq(w.points[0],56,"Germany's points") eq(w.points[2],23,"France's points")
eq(votes(0,1,"84:46",2),2) eq(votes(0,1,"82:50",2),1) eq(votes(2,1,"84:46",2),1) eq(votes(2,1,"82:50",2),1)
War.Keep(S,world,0,1,"82:50",false) turn()
eq(find("RESULT","84:46").result,"WON") eq(find("RESULT","82:50").result,"BACK") eq(at(82,50).p,2) eq(at(84,46).p,0) eq(#S.wars,0) assert(find("PEACE"))
'''
rule_tests = {
 "the plan's example comes out as written": EXAMPLE,
 'an attacker has 5 goals, a defender 2': 'w=War.Begin(S,world,0,2) w.goals={} n=0 for _,c in ipairs(C) do if c.p==2 and War.AddGoal(S,world,0,1,"CITY",2,c.x,c.y) then n=n+1 end end eq(War.AddGoal(S,world,1,1,"UNITS",2),true) eq(War.AddGoal(S,world,1,1,"UNITS",2),false) eq(n,4) HUM[2]=true eq(War.AddGoal(S,world,2,1,"CITY",0,89,45),true) eq(War.AddGoal(S,world,2,1,"CITY",1,86,40),true) eq(War.AddGoal(S,world,2,1,"UNITS",0),false)',
 'goals are fixed after 3 turns': 'War.Begin(S,world,0,2) turn(3) eq(War.AddGoal(S,world,0,1,"UNITS",2),false)',
 'nobody can set goals in a war of others, or on a friend': 'War.Begin(S,world,0,2) eq(War.AddGoal(S,world,3,1,"UNITS",2),false) eq(War.AddGoal(S,world,0,1,"UNITS",1),false) eq(War.AddGoal(S,world,0,1,"CITY",2,75,57),false)',
 'the capital is worth 40': 'w=War.Begin(S,world,0,2) War.AddGoal(S,world,0,1,"CITY",2,79,48) eq(w.goals[#w.goals].worth,40)',
 'France wants the city nearest Alsace-Lorraine': 'at(84,46).p=0 w=War.Begin(S,world,2,0) eq(w.goals[1].x,84) eq(w.goals[1].y,46)',
 'Poland wants Silesia, not what lies nearest': 'at(97,47) add=nil table.insert(C,{x=96,y=48,p=0}) table.insert(C,{x=102,y=52,p=0}) w=War.Begin(S,world,4,0) eq(w.goals[1].x,96)',
 'fatigue follows the plan': 'War.Begin(S,world,0,2) turn(25) kill(0,2,12) kill(2,0,6) take(0,84,46) take(0,82,50) eq(S.fat[2],25+24-6+20) take(0,79,48) eq(S.fat[2],100) eq(S.fat[1],25)',
 'fatigue falls in peace': 'S.fat[3]=9 turn(3) eq(S.fat[3],3) turn(3) eq(S.fat[3],0)',
 'no conference in the first 10 turns': 'War.Begin(S,world,0,2) S.fat[2]=60 turn(9) eq(War.Ask(S,world,0,1),false) turn(1) eq(War.Ask(S,world,0,1),true)',
 'a fresh computer country refuses, and asking cannot be repeated for points': 'w=War.Begin(S,world,0,2) turn(10) p=w.points[0] or 0 eq(War.Ask(S,world,0,1),true) eq(w.conference,nil) eq(w.points[0]-p,3) for i=1,9 do turn() eq(War.Ask(S,world,0,1),false) end turn() eq(War.Ask(S,world,1,1),true)',
 'peace without demands is always accepted, and the captured cities can go back': 'w=War.Begin(S,world,0,2) take(0,84,46) turn(10) eq(War.Ask(S,world,0,1,true),true) eq(w.conference,nil) turn() assert(w.conference) eq(War.FindDemand(w,"GOLD1"),nil) turn() eq(at(84,46).p,2)',
 'a computer country waits quietly: one request, 10 turns after a no': 'w=War.Begin(S,world,2,0) S.fat[2]=45 turn(12) a=w.asks[1] assert(a and not a.answer) t=a.turn War.Answer(S,world,0,1,false) t=w.asks[1].turn eq(w.points[2]>=3,true) n=0 for i=1,40 do S.fat[2]=60 S.fat[0]=0 S.fat[1]=0 turn() if w.asks[1].turn~=t and not w.conference then n=n+1 t=w.asks[1].turn War.Answer(S,world,1,1,false) end end assert(n>=3 and n<=4,n)',
 'either team player can accept for both': 'w=War.Begin(S,world,2,0) S.fat[2]=60 turn(11) eq(War.Answer(S,world,1,1,true),true) turn() assert(w.conference)',
 'a worn out country cannot refuse': 'w=War.Begin(S,world,0,2) turn(10) HUM[2]=true S.fat[2]=100 eq(War.Ask(S,world,0,1),true) turn() assert(w.conference)',
 'a worn out player cannot refuse either': 'w=War.Begin(S,world,2,0) S.fat[2]=60 turn(11) S.fat[1]=100 War.Answer(S,world,0,1,false) turn() assert(w.conference)',
 'votes cost 10, 20, 30, also within a team': 'w=War.Begin(S,world,0,2) take(0,84,46) turn(10) S.fat[2]=60 w.points={[0]=100,[1]=100,[2]=0} War.Ask(S,world,0,1) turn() w.points={[0]=100,[1]=100} eq(votes(0,1,"84:46",1),1) eq(w.points[0],90) War.Vote(S,world,1,1,"84:46",true) eq(w.points[1],80) War.Vote(S,world,0,1,"84:46",true) eq(w.points[0],60) eq(War.Vote(S,world,1,1,"84:46",false),false) eq(War.Vote(S,world,0,1,"84:46",false),true) eq(w.points[0],90)',
 'a capital has one vote against it': 'd={side=1,against=1,votes={{0},{}}} eq(War.Passes(d),false) d.votes[1]={0,0} eq(War.Passes(d),true) eq(War.Passes({side=1,against=0,votes={{0},{2}}}),false)',
 'a city that was no war goal starts with a vote against it, a capital with one more': 'w=War.Begin(S,world,0,2) w.goals={} War.AddGoal(S,world,0,1,"CITY",2,84,46) take(0,84,46) take(0,82,50) take(0,79,48) turn(10) S.fat[2]=60 War.Ask(S,world,0,1) turn() eq(War.FindDemand(w,"84:46").against,0) eq(War.FindDemand(w,"82:50").against,1) eq(War.FindDemand(w,"79:48").against,2)',
 'the winner cannot drag a war on: 5 turns after the enemy is worn out the conference opens': 'w=War.Begin(S,world,0,2) turn(20) S.fat[2]=99 turn() eq(w.broken[2],T) n=0 while not w.conference do turn() n=n+1 for _,k in ipairs({1,2}) do if w.asks[k] and not w.asks[k].answer then War.Answer(S,world,0,1,false) end end end eq(n,5)',
 'winning fights does not stop that clock, and it never beats the first 10 turns': 'w=War.Begin(S,world,0,2) S.fat[2]=100 turn() kill(2,0,30) turn(8) eq(w.conference,nil) turn() assert(w.conference)',
 'keeping a city that was not won': 'w=War.Begin(S,world,0,2) take(0,84,46) turn(10) S.fat[2]=60 War.Ask(S,world,0,1) turn(2) eq(find("RESULT","84:46").result,"KEPT") eq(at(84,46).p,0)',
 'a retaken city is worth 10 and no longer on the table': 'w=War.Begin(S,world,0,2) take(0,84,46) n=w.points[2] or 0 take(2,84,46) eq(w.points[2],n+10) eq(next(w.taken),nil)',
 'gold is paid for 30 turns, and stops with a new war': 'w=War.Begin(S,world,0,2) turn(10) S.fat[2]=60 w.points[0]=200 War.Ask(S,world,0,1) turn() w.points[0]=200 votes(0,1,"GOLD1",5) turn(20) n=0 for _,a in ipairs(ACTS) do if a.act=="GOLD" then n=n+1 end end eq(n,20) turn(20) n=0 for _,a in ipairs(ACTS) do if a.act=="GOLD" then n=n+1 end end eq(n,30)',
 'a destroyed country ends the war': 'War.Begin(S,world,0,4) DEAD[4]=true for _,c in ipairs(C) do if c.p==4 then c.p=0 end end turn() eq(#S.wars,0) assert(find("OVER"))',
 'two wars at once stay apart': 'a=War.Begin(S,world,0,2) b=War.Begin(S,world,3,0) kill(0,3,2) eq(b.points[0],2) eq(a.points[0],nil) take(0,75,57) eq(next(a.taken),nil) assert(b.taken["75:57"].capital)',
 'only attacks and captured cities raise tension, not time or destroyed units; giving a city back takes off what it had added': 'War.Begin(S,world,0,4) eq(heat(),20) kill(0,4,3) turn(9) eq(heat(),20) take(0,101,46) eq(heat(),32) take(4,101,46) eq(heat(),32) turn() eq(heat(),20) eq(S.score[0],20) eq(War.Tension(S),10)',
 'each country loses half a point a turn in peace, also while others fight; one at war loses nothing': 'S.joining=false War.Begin(S,world,2,0) War.Begin(S,world,3,4) S.score={[2]=20,[3]=20} table.remove(S.wars,1) turn(4) eq(S.score[2],16) eq(S.score[3],20) S.wars={} turn(16) eq(S.score[2],nil) eq(S.score[3],4) turn(9) eq(heat(),0) eq(next(S.score),nil)',
 'each country has its own score, and world tension is the sum, at most 100': 'War.Begin(S,world,0,2) War.Begin(S,world,3,4) eq(War.Score(S,0),10) eq(War.Score(S,1),0) eq(War.Score(S,3),10) eq(War.Tension(S),20) War.Blame(S,2,150) War.Blame(S,4,150) eq(War.Tension(S),100) War.Blame(S,2,500) eq(War.Score(S,2),100) War.Blame(S,2,-500) eq(S.score[2],nil)',
 'the main threat is whoever is clearly ahead and past 15': 'S.score={[2]=29} turn() eq(S.threat,nil) S.score={[2]=31} turn() eq(S.threat,2) eq(S.news[1].result,"THREAT") eq(S.news[1].by,2) S.score={[3]=60,[4]=51} S.threat=nil turn() eq(S.threat,nil,"a lead of 4.5") S.score={[3]=61,[4]=51} turn() eq(S.threat,3)',
 'a tie: nobody becomes the main threat, and whoever is it stays it': 'S.score={[2]=50,[3]=50} turn(3) eq(S.threat,nil) eq(#(S.news or {}),0) S.threat=3 turn(3) eq(S.threat,3) eq(#(S.news or {}),0)',
 'the title does not jump back and forth, and is lost below 10': 'S.score={[3]=40} turn() eq(S.threat,3) for i=1,6 do S.score={[3]=40,[2]=i%2==0 and 49 or 33} turn() eq(S.threat,3) end S.score={[3]=40,[2]=51} turn() eq(S.threat,2) S.score={[2]=22} turn() eq(S.threat,2) S.score={[2]=20} turn() eq(S.threat,nil) eq(S.news[1].result,"CALM") eq(S.news[1].by,2)',
 'two teammates: separate scores, and the one with more is named': 'S.score={[0]=40,[1]=44} turn() eq(S.threat,1) S.score={[0]=48,[1]=44} turn() eq(S.threat,1) S.score={[0]=60,[1]=44} turn() eq(S.threat,0) S.score={[0]=44,[1]=44,[2]=30} S.threat=nil turn() eq(S.threat,0)',
 'any country can be the main threat: the others join against France, its teammate and players do not': 'NAME[4]="CIVILIZATION_SPAIN" NAME[1]="CIVILIZATION_RWW_POLAND" TEAM[1]=2 HUM[1]=false War.Begin(S,world,2,4) S.score={[2]=130} turn(20) eq(S.threat,2) n=0 for _,a in ipairs(ACTS) do if a.act=="JOIN" then eq(a.by,3) eq(a.team,2) n=n+1 end end assert(n>0)',
 'nobody joins against the main threat while it has attacked nobody': 'S.score={[2]=120} War.Begin(S,world,4,2) turn(9) eq(S.threat,2) eq(find("JOIN"),nil)',
 'nobody joins against an attacker that is not the main threat': 'War.Begin(S,world,0,4) S.score={[0]=30,[2]=90} turn(9) eq(S.threat,2) eq(find("JOIN"),nil)',
 'another main threat in the middle of a war: whoever joined stays in, new ones go against the new one': 'NAME[4]="CIVILIZATION_SPAIN" NAME[1]="CIVILIZATION_NORWAY" HUM[1]=false TEAM[1]=9 War.Begin(S,world,0,4) S.score={[0]=44} turn() j=find("JOIN") eq(j.by,2) War.Begin(S,world,2,0,true) War.Begin(S,world,3,4) S.score={[0]=44,[3]=80} ACTS={} turn(12) eq(S.threat,3) assert(War.Between(S,world,2,0)) n=0 for _,a in ipairs(ACTS) do if a.act=="JOIN" then eq(a.team,3) eq(a.by,1) n=n+1 end end assert(n>0)',
 'an ally of the main threat does not join until the alliance is over': 'ally=true world.Allied=function(a,b) return ally and (a==3 and b==0 or a==0 and b==3) end War.Begin(S,world,0,4) hot(60) turn(2) for _,a in ipairs(ACTS) do assert(a.act~="JOIN" or a.by==2) end ally=false ACTS={} turn() for _,a in ipairs(ACTS) do if a.act=="JOIN" and a.by==3 then ok=true end end assert(ok)',
 'nobody knows who attacked: no tension for anyone, for the war, its cities or keeping them, and nobody joins': 'w=War.Begin(S,world,0,2,false,nil,nil,"UNSURE") eq(heat(),0) take(0,84,46) take(2,89,45) eq(heat(),0) turn(10) S.fat[2]=60 War.Ask(S,world,0,1) turn(2) eq(find("RESULT","84:46").result,"KEPT") eq(heat(),0) War.Begin(S,world,0,4,false,nil,nil,"UNSURE") hot(100) turn(9) eq(S.threat,0) eq(find("JOIN"),nil)',
 'an ally that is called in: that war adds nothing for being declared, cities count for the attacker alone': 'War.Begin(S,world,0,4) War.Begin(S,world,0,3,false,nil,nil,"PULLED") eq(heat(),20) take(3,89,45) eq(heat(),20) take(0,72,61) eq(S.score[0],32) eq(S.score[3],nil)',
 'an ally that is called in when the first war did not count: this one does not count either': 'War.Begin(S,world,0,4,false,nil,nil,"UNSURE") War.Begin(S,world,0,3,false,nil,nil,"PULLED") War.Begin(S,world,0,2,false,nil,nil,"PULLED") take(0,72,61) take(0,84,46) eq(heat(),0)',
 'whoever joins against the main threat gets no score, for the war, its cities or keeping them': 'HUM[3]=true w=War.Begin(S,world,3,0,true) take(3,89,45) eq(heat(),0) turn(10) S.fat[0]=60 War.Ask(S,world,3,1) War.Answer(S,world,0,1,true) turn(2) eq(find("RESULT","89:45").result,"KEPT") eq(heat(),0)',
 'cities that the attacker takes from countries that joined against it count': 'War.Begin(S,world,0,4) War.Begin(S,world,3,0,true) take(0,72,61) eq(S.score[0],32) eq(S.score[3],nil)',
 'a country that was attacked: its conquests add nothing, but keeping a city it did not win does': 'HUM[2]=true War.Begin(S,world,0,2) take(2,89,45) eq(S.score[2],nil) turn(10) S.fat[0]=60 War.Ask(S,world,2,1) War.Answer(S,world,0,1,true) turn(2) eq(find("RESULT","89:45").result,"KEPT") eq(S.score[2],16)',
 'a city counts once, however often it changes hands, and a city of the own team never': 'War.Begin(S,world,0,2) War.Begin(S,world,3,0) for i=1,3 do take(0,84,46) take(2,84,46) end eq(S.score[0],32) take(3,86,40) take(0,86,40) eq(S.score[0],32) eq(S.score[3],20+12)',
 'a city that both teammates took costs each of them, and giving it back clears both': 'War.Begin(S,world,0,2) take(0,84,46) take(2,84,46) take(1,84,46) eq(S.score[0],32) eq(S.score[1],12) take(2,84,46) turn() eq(S.score[0],20) eq(S.score[1],nil)',
 'the score of a destroyed country is gone, and with it the title': 'S.score={[4]=80,[2]=10} turn() eq(S.threat,4) DEAD[4]=true turn() eq(S.score[4],nil) eq(S.threat,nil) eq(War.Tension(S),4)',
 'a save from 0.2, in the middle of a war: scores start from nothing and it plays on': 'War.Begin(S,world,0,4) take(0,101,46) S.score,S.took,S.threat,S.against=nil,nil,nil,nil S.heat=130 S=War.Upgrade(War.Unpack(War.Pack(S))) eq(S.heat,nil) eq(War.Tension(S),0) turn(5) take(4,101,46) turn() take(0,104,50) eq(War.Score(S,0),6) t=War.Pack(S) eq(War.Pack(War.Upgrade(War.Unpack(t))),t)',
 'a city freed by a friend clears what both had added for it, once': 'War.Begin(S,world,0,2) War.Begin(S,world,3,0) take(0,84,46) take(3,84,46) turn() h=heat() at(84,46).p=2 turn() eq(heat(),h-24) turn() eq(heat(),h-24)',
 'keeping raises tension by 8 for the holder, giving back takes off what the city had added': 'w=War.Begin(S,world,0,2) take(0,84,46) take(0,82,50) eq(S.score[0],44) turn(10) S.fat[2]=60 War.Ask(S,world,0,1) turn() War.Keep(S,world,0,1,"82:50",false) eq(War.KeepCost(w,1),16) eq(War.BackGain(S,"82:50"),12) S.joining=false turn() eq(S.score[0],44+16) turn() eq(S.score[0],60-1-12) at(84,46).p=2 turn() eq(S.score[0],47-1-12-16)',
 'one attack stays below 20, two wars with four cities pass 40, and 80 needs four attacks and seven cities': 'S.joining=false War.Begin(S,world,0,4) turn(9) eq(War.Tension(S),10) take(0,101,46) eq(War.Tension(S),16) turn() eq(S.threat,0) take(0,104,50) eq(War.Tension(S),22) War.Begin(S,world,0,2) take(0,84,46) take(0,82,50) eq(War.Tension(S),44) take(0,78,36) take(0,79,48) eq(War.Tension(S),56) War.Begin(S,world,0,3) take(0,72,61) take(0,75,57) assert(War.Tension(S)<80) eq(War.Tension(S),78)',
 'joining does not raise tension': 'War.Begin(S,world,0,4) h=heat() War.Begin(S,world,3,0,true) eq(heat(),h)',
 'joining needs a war that the main threat itself started': 'hot(200) War.Begin(S,world,2,4) turn(3) eq(find("JOIN"),nil)',
 'high tension: the stages still come 5 turns apart': 'NAME[2]="CIVILIZATION_AMERICA" hot(200) War.Begin(S,world,0,4) turn() eq(find("JOIN").by,3) War.Begin(S,world,3,0,true) ACTS={} turn(4) eq(find("JOIN"),nil) turn() eq(find("JOIN").by,2)',
 'a refused declaration is tried again, a player is never drawn in': 'hot(60) HUM[2]=true War.Begin(S,world,0,4) turn(3) n=0 for _,a in ipairs(ACTS) do if a.act=="JOIN" then eq(a.by,3) n=n+1 end end eq(n,3)',
 'a country that made peace stays out, until there is peace with all': 'hot(60) War.Begin(S,world,0,4) w=War.Begin(S,world,3,0,true) turn(2) table.remove(S.wars,2) ACTS={} turn(3) for _,a in ipairs(ACTS) do assert(a.act~="JOIN" or a.by==2) end S.wars={} turn() hot(60) War.Begin(S,world,0,4) ACTS={} turn() eq(find("JOIN").by,2) n=0 for _,a in ipairs(ACTS) do if a.act=="JOIN" then n=n+1 end end eq(n,2)',
 'nobody joins within 10 turns of a conference with the same side': 'w=War.Begin(S,world,0,3) turn(10) S.fat[3]=60 War.Ask(S,world,0,1) turn(2) eq(#S.wars,0) hot(60) turn() hot(60) War.Begin(S,world,0,4) ACTS={} turn(8) for _,a in ipairs(ACTS) do assert(a.act~="JOIN" or a.by==2) end t=T turn() for _,a in ipairs(ACTS) do if a.act=="JOIN" and a.by==3 then ok=true end end assert(ok)',
 'joining can be switched off': 'S.joining=false hot(200) War.Begin(S,world,0,4) turn(20) eq(find("JOIN"),nil)',
 'saving and loading changes nothing': EXAMPLE.split('War.Keep')[0] + 't=War.Pack(S) U=War.Unpack(t) eq(War.Pack(U),t) S=U w=S.wars[1] turn() eq(at(82,50).p,0) eq(#S.wars,0)',
 # Found by the independent review of 27 December 2026
 'what is taken during a conference goes back': 'w=War.Begin(S,world,0,2) take(0,84,46) turn(10) War.Ask(S,world,0,1,true) turn() take(0,79,48) take(2,84,46) turn() eq(at(79,48).p,2) eq(at(84,46).p,2) eq(#S.wars,0)',
 'a city that was won is handed over even if it was retaken meanwhile': 'w=War.Begin(S,world,0,2) take(0,84,46) turn(10) S.fat[2]=60 War.Ask(S,world,0,1) turn() w.points={[0]=500} votes(0,1,"84:46",9) take(2,84,46) turn() eq(at(84,46).p,0) h=heat() turn(1) eq(heat(),h-1)',
 'fighting during a conference gives no points': 'w=War.Begin(S,world,0,2) take(0,84,46) turn(10) S.fat[2]=60 War.Ask(S,world,0,1) turn() a,b=w.points[0],w.points[2] kill(0,2,5) take(2,84,46) eq(w.points[0],a) eq(w.points[2],b)',
 'an ignored request counts as refused after 3 turns': 'w=War.Begin(S,world,2,0) S.fat[2]=60 turn(10) assert(w.asks[1]) p=w.points[2] or 0 turn(2) eq(w.asks[1].answer,nil) turn() eq(w.asks[1].answer,"NO") eq(w.points[2],p+3)',
 'a freed city goes to its own country': 'War.Begin(S,world,0,2) HUM[0]=false HUM[1]=false w=War.Begin(S,world,3,0) w.goals={} take(0,84,46) take(3,84,46) turn(10) S.fat[0]=60 War.Ask(S,world,3,2,true) turn(2) eq(at(84,46).p,2)',
 'reaching 100 for a moment starts the clock': 'w=War.Begin(S,world,0,2) S.fat[2]=99 kill(0,2,1) kill(2,0,2) assert(S.fat[2]<100) eq(w.broken[2],T)',
 'a worn out player gets the 5 turns if the enemy is fresh': 'w=War.Begin(S,world,2,0) turn(15) S.fat[0]=100 turn(5) eq(w.conference,nil) turn() assert(w.conference)',
 'a city of your own is no war goal': 'HUM[2]=true w=War.Begin(S,world,2,0) take(0,84,46) eq(War.AddGoal(S,world,2,1,"CITY",0,84,46),false)',
 'retaking pays once for each city': 'w=War.Begin(S,world,0,2) n=w.points[2] or 0 for i=1,5 do take(0,84,46) take(2,84,46) end eq(w.points[2],n+10)',
 'a teammate inherits the points of a destroyed country': 'w=War.Begin(S,world,0,2) w.goals={} War.AddGoal(S,world,1,1,"CITY",2,84,46) take(0,84,46) DEAD[1]=true turn(10) S.fat[2]=60 War.Ask(S,world,0,1) turn() assert(w.points[0]>=25)',
 'a city that was won counts as the winner\'s own': 'w=War.Begin(S,world,0,2) take(0,84,46) turn(10) S.fat[2]=60 War.Ask(S,world,0,1) turn() w.points={[0]=500} votes(0,1,"84:46",9) turn() eq(S.first["84:46"],nil) War.Begin(S,world,2,0) h=heat() take(2,84,46) eq(heat(),h+12) eq(S.score[2],32)',
 'only the holder chooses about a city': 'w=War.Begin(S,world,0,2) take(0,84,46) turn(10) S.fat[2]=60 War.Ask(S,world,0,1) turn() eq(War.Keep(S,world,1,1,"84:46",false),false) eq(War.Keep(S,world,0,1,"84:46",false),true)',
 'the game refuses the peace: the conference waits, nothing is handed over': 'w=War.Begin(S,world,0,2) take(0,84,46) turn(10) War.Ask(S,world,0,1,true) turn() ok=false world.Peace=function() return ok end turn(3) eq(#S.wars,1) eq(at(84,46).p,0) ok=true turn() eq(#S.wars,0) eq(at(84,46).p,2)',
 # The changes the user chose on 27 December 2026
 'a computer country gives back a goal city it did not win': 'w=War.Begin(S,world,2,0) w.goals={} War.AddGoal(S,world,2,1,"CITY",0,89,45) take(2,89,45) turn(10) S.fat[2]=60 War.Ask(S,world,0,1) turn() eq(War.FindDemand(w,"89:45").against,0) w.points[0]=500 votes(0,1,"89:45",9) turn() eq(find("RESULT","89:45").result,"BACK") eq(at(89,45).p,0)',
 'who joined because of tension accepts peace without demands only from 25 fatigue': 'w=War.Begin(S,world,3,0,true) turn(10) S.fat[3]=24 eq(War.Ask(S,world,0,1,true),true) eq(w.agreed,nil) eq(w.asks[2].answer,"NO") turn(10) S.fat[3]=25 War.Ask(S,world,0,1,true) assert(w.agreed)',
 'nobody joins against a victim, but tension rises': 'hot(70) War.Begin(S,world,4,0) eq(heat(),90) turn(9) eq(find("JOIN"),nil)',
 'a victim that attacks another one is an aggressor': 'hot(70) War.Begin(S,world,4,0) turn(3) War.Begin(S,world,1,3) turn() eq(find("JOIN").by,2)',
 'joining goes on while one that joined still fights, not for a war the enemy started': 'NAME[4]="CIVILIZATION_AMERICA" a=War.Begin(S,world,0,2) b=War.Begin(S,world,3,0,true) S.threat=0 eq(War.Foe(S,world),1) table.remove(S.wars,1) eq(War.Foe(S,world),1) S.wars={} War.Begin(S,world,2,0) eq(War.Foe(S,world),nil)',
 'wiping out a country costs 8 tension for each city kept': 'w=War.Begin(S,world,0,4) take(0,104,50) take(0,101,46) DEAD[4]=true h=heat() S.joining=false turn() eq(#S.wars,0) eq(heat(),h+2*16) for _,x in ipairs(S.news) do if x.result=="OVER" then n=x end end eq(n.raised,32) eq(n.cities,2)',
}
# Made-up wars: every side fights at random (only here in the test), computers and players choose freely; saved and loaded every turn.
FUZZ = r'''
local r=SEED; local function rnd(n) r=(r*1103515245%2147483648+12345)%2147483648 return math.floor(r/65536)%n end
LONG=0; local function check()
 for _,w in ipairs(S.wars) do for p,n in pairs(w.points) do assert(n>=0 and n==math.floor(n),"points "..n) end local b=math.min(w.broken[1] or 9999,w.broken[2] or 9999) assert(w.conference or T-b<5 or T-w.start<10,"dragged on") LONG=math.max(LONG,T-w.start) end
 local sum=0 for p,n in pairs(S.score) do assert(n>0 and n<=200 and n==math.floor(n) and not DEAD[p],"score "..n) sum=sum+n end eq(War.Tension(S),math.floor(math.min(200,sum)/2)) if S.threat then assert(S.score[S.threat]>=20 and not DEAD[S.threat]) for p,n in pairs(S.score) do assert(TEAM[p]==TEAM[S.threat] or n-S.score[S.threat]<10,"somebody else is clearly ahead") end end
 for p,f in pairs(S.fat) do assert(f>=0 and f<=100) end
 local t=War.Pack(S) S=War.Unpack(t) assert(War.Pack(S)==t) TRACE[#TRACE+1]=t end
TRACE={}; ENDED=0; HUM={}; for p=0,4 do HUM[p]=rnd(3)==0 end
for i=1,220 do
 local a,b=rnd(5),rnd(5)
 if TEAM[a]~=TEAM[b] then
  local w=War.Between(S,world,a,b)
  if not w then if rnd(12)==0 then War.Begin(S,world,a,b) end
  else
   if rnd(2)==0 then kill(a,b,1) end
   if rnd(6)==0 then local l=world.Cities(b) if #l>0 then local c=l[rnd(#l)+1] take(a,c.x,c.y) end end
   if HUM[a] then
    War.AddGoal(S,world,a,w.id,rnd(2)==0 and "UNITS" or "CITY",b,C[rnd(#C)+1].x,C[rnd(#C)+1].y) local g=w.goals[rnd(4)+1] if g then War.RemoveGoal(S,world,a,w.id,g.kind,g.target,g.x,g.y) end
    War.Ask(S,world,a,w.id,rnd(5)==0) War.Answer(S,world,a,w.id,rnd(2)==0)
    if w.conference then for _,d in ipairs(w.conference.demands) do War.Vote(S,world,a,w.id,d.key,rnd(4)>0) War.Keep(S,world,a,w.id,d.key,rnd(2)==0) end end
   end
  end
 end
 for p=0,4 do local n=#world.Cities(p) if n==0 and not DEAD[p] and rnd(4)==0 then DEAD[p]=true end end
 local n=#ACTS turn() check()
 for j=n+1,#ACTS do local a=ACTS[j] if a.act=="JOIN" then      -- the pretend game sometimes refuses
  assert(not HUM[a.by],"a player was dragged in") local foe for p=0,4 do if TEAM[p]==a.team and not DEAD[p] then foe=foe or p end end
  assert(foe and not War.Between(S,world,a.by,foe),"already at war") if rnd(3)>0 then War.Begin(S,world,a.by,foe,true) JOINED=(JOINED or 0)+1 end end end
end
for _,a in ipairs(ACTS) do if a.act=="PEACE" then ENDED=ENDED+1 end end
SUM=ENDED..","..(JOINED or 0)..","..LONG..","..#table.concat(TRACE)
'''
# ===== The whole add-on in a pretend Civ 6
GAME = r'''
LOG={} function print(s) LOG[#LOG+1]=s end PROP=PROP or {}
local function ev() return setmetatable({},{__index=function(t,k) local e={f={}} e.Add=function(f) e.f[#e.f+1]=f end rawset(t,k,e) return e end}) end
GameEvents=ev() function fire(n,...) for _,f in ipairs(GameEvents[n].f) do f(...) end end
include=function() end
local function k(a,b) return math.min(a,b)*10+math.max(a,b) end
Game={GetProperty=function(_,k) return PROP[k] end,SetProperty=function(_,k,v) assert(type(v)=="string" or type(v)=="number") PROP[k]=v end,GetCurrentGameTurn=function() return T end,GetGameDiplomacy=function() if NOLIST then error("no such call") end return {GetGrievanceLogEntries=function(_,a,b) return GRIEV[k(a,b)] end} end}
TEXT=TEXT or {LOC_DIPLO_GRIEVANCE_LOG_WAR_DECLARED="War Declared between us",LOC_DIPLO_GRIEVANCE_LOG_WAR_DECLARED_ALLY="War Declared on Ally: {1}",LOC_DIPLO_GRIEVANCE_LOG_CITY_STATE_WAR_DECLARED="War Declared on City-State: {1}",FRIEND="War Declared on Friend: {1}"} GRIEV=GRIEV or {}
Locale={Lookup=function(t,a) return ((TEXT[t] or t):gsub("{1}",function() return a or "?" end)) end}
function note(a,b,text,by,turn) local l=GRIEV[k(a,b)] or {} GRIEV[k(a,b)]=l l[#l+1]={Turn=turn or T,Initiator=by,Target=by==a and b or a,Amount=50,Description=text} end      -- the game's list of grievances
WARTEXT="LOC_DIPLO_GRIEVANCE_LOG_WAR_DECLARED"
DENOUNCED="LOC_DIPLO_GRIEVANCE_LOG_DENOUNCED"
function serbia(protector,enemy) MINORS={23} Players[23]={IsMajor=function() return false end,GetInfluence=function() return {GetSuzerain=function() return protector end} end,GetDiplomacy=function() return {IsAtWarWith=function(_,o) return o==enemy end} end} end
CSTEXT="LOC_DIPLO_GRIEVANCE_LOG_CITY_STATE_WAR_DECLARED"
OFF={RWAR_CRISIS=0,RWAR_HOME=0,RWAR_AMBITION=false,RWAR_REVENGE=0,RWAR_NOLOYALTY=0} SWITCH=OFF GameConfiguration={GetValue=function(k) return SWITCH[k] end} WarTypes={FORMAL_WAR=1} MapConfiguration={GetValue=function(k) assert(k=="ReliveAtlanticEntry") return OPTION end} ATWAR={} NEVER={} GOLD={}
local function iter(l) local i=0 return function() i=i+1 if l[i] then return i,l[i] end end end
CityTransferTypes={BY_GIFT=1}
GameInfo={DiplomaticStates={[1]={StateType="DIPLO_STATE_DECLARED_FRIEND"},[5]={StateType="DIPLO_STATE_NEUTRAL"}},GameSpeeds={[1]={CostMultiplier=100}},Technologies=setmetatable({},{__index=function(_,k) return {Index=k} end}),Units={{Combat=40,RangedCombat=0,Bombard=0},{Combat=0,RangedCombat=0,Bombard=0}}} GameConfiguration.GetGameSpeedType=function() return 1 end TECH={} ARMY={} FRIENDS={}
CityManager={GetCityAt=function(x,y) local c=at(x,y) return c and {GetOwner=function() return c.p end,GetX=function() return x end,GetY=function() return y end,ChangeLoyalty=function(_,n) c.loyal=math.min(100,(c.loyal or 0)+n) end,c=c} or nil end,TransferCity=function(o,to,how) assert(how==1) if NOGIFT then error("no such call") end o.c.p=to end}
UNIT={} Players={} PlayerConfigurations={}
for p=0,4 do GOLD[p]=95 PlayerConfigurations[p]={GetCivilizationTypeName=function() return NAME[p] end}
 local d={HasMet=function() return true end,HasAllied=function() return false end,HasDeclaredFriendship=function(_,o) return FRIENDS[k(p,o)] or false end,IsAtWarWith=function(_,o) return ATWAR[k(p,o)] or false end,NeverMakePeaceWith=function(_,o) NEVER[k(p,o)]=true end,DeclareWarOn=function(_,o,t,f) assert(t==1 and f==true) if not REFUSE then declare(p,o) end end,MakePeaceWith=function(_,o) for a=0,4 do for b=0,4 do if TEAM[a]==TEAM[p] and TEAM[b]==TEAM[o] then ATWAR[k(a,b)]=nil end end end end}
 Players[p]={GetTeam=function() return TEAM[p] end,IsHuman=function() return HUM[p] or false end,IsAlive=function() return not DEAD[p] end,IsMajor=function() return true end,GetDiplomacy=function() return UI_NOW and {HasMet=d.HasMet,IsAtWarWith=d.IsAtWarWith} or d end,GetDiplomaticAI=function() return {GetDiplomaticStateIndex=function(_,o) assert(UI_NOW) return FRIENDS[k(p,o)] and 1 or 5 end} end,
  GetTreasury=function() return {GetGoldBalance=function() return GOLD[p] end,ChangeGoldBalance=function(_,n) GOLD[p]=GOLD[p]+n end} end,
  GetUnits=function() return {FindID=function(_,id) return UNIT[id] end,Members=function() return iter(ARMY[p] or {}) end} end,GetTechs=function() return {HasTech=function(_,t) return TECH[t]==true end} end,
  GetCities=function() local l={} for _,c in ipairs(C) do if c.p==p then l[#l+1]={GetX=function() return c.x end,GetY=function() return c.y end,GetOriginalOwner=function() return c.first or c.p end} end end return {Members=function() return iter(l) end,GetCapitalCity=function() return l[1] end} end}
end
PlayerManager={GetAliveMajorIDs=function() return world.Majors() end,GetAliveMinorIDs=function() return MINORS or {} end} Map={GetPlotDistance=world.Distance}
function declare(a,b) for x=0,4 do for y=0,4 do if TEAM[x]==TEAM[a] and TEAM[y]==TEAM[b] then if not QUIET and not ATWAR[k(x,y)] then note(x,y,Locale.Lookup(WARTEXT),x) end ATWAR[k(x,y)]=true end end end if HUM[a] and not MUTE then cmd(a,{Do="DECLARED",Against=b}) end end      -- a human's own screen reports it
function act(a,b) fire("PlayerTurnStarted",a) declare(a,b) fire("PlayerTurnStarted",a+1) end
function war(a,b) return ATWAR[k(a,b)] or false end
function go(n) for i=1,n or 1 do T=T+1 fire("OnGameTurnStarted",T) for p=0,4 do fire("PlayerTurnStarted",p) fire("PlayerTurnStartComplete",p) end fire("PlayerTurnStarted",63) end end
function cmd(p,t) fire("RWAR_Command",p,t) end
function state() return War.Unpack(PROP.RWAR_STATE) end
function logged(t) for _,l in ipairs(LOG) do if l:find(t,1,true) then return true end end return false end
function die(id) UNIT[id]={IsDead=function() return true end,IsDelayedDeath=function() return false end} end
'''
PLAY = r'''
go(1) act(2,0) w=state().wars[1] eq(w.teams[1],2,"the attacker's team") eq(#state().wars,1) assert(NEVER[2] and NEVER[12])
cmd(0,{Do="GOAL",War=1,Kind="CITY",Target=2,X=84,Y=46}) eq(#state().wars[1].goals,#w.goals+1)
die(5) UNIT[6]={IsDead=function() return false end,IsDelayedDeath=function() return false end}
for i=1,20 do fire("OnCombatOccurred",0,6,2,5) end at(84,46).p=0 fire("CityConquered",0,2,99,84,46) go(12)
cmd(1,{Do="ASK",War=1,Free=0}) go(1) assert(state().wars[1].conference,"no conference")
cmd(0,{Do="VOTE",War=1,Key="84:46",More=1}) cmd(0,{Do="VOTE",War=1,Key="84:46",More=1}) cmd(0,{Do="VOTE",War=1,Key="GOLD2",More=1}) cmd(1,{Do="KEEP",War=1,Key="84:46",Keep=0}) eq(state().wars[1].conference.demands[1].keep,true) cmd(0,{Do="KEEP",War=1,Key="84:46",Keep=0})
'''
FRIENDS = 'TEAM[1]=5 HUM[1]=false OPTION=true go(1) '      # Italy as a friend in a team of its own, played by the computer
game_tests = {
 # Who attacked, from the game's list of grievances: the cases measured in Civ 6 on 28 December 2026
 'the list: a joint war, Germany is not blamed for the half declared in another country\'s turn': 'go(1) fire("PlayerTurnStarted",0) declare(2,0) declare(4,0) fire("PlayerTurnStarted",1) local s=state() eq(#s.wars,2) for _,w in ipairs(s.wars) do assert(w.teams[1]~=1,"Germany is blamed") eq(w.teams[2],1) end assert(logged("the game says so")) assert(not logged("ERROR"))',
 'the war the list is silent about adds no tension, one it names does': 'go(1) QUIET=true act(3,4) eq(heat(state()),0) eq(state().wars[1].uncounted,true) assert(logged("adds no tension")) at(101,46).p=3 fire("CityConquered",3,4,9,101,46) eq(heat(state()),0) QUIET=false act(2,3) eq(state().score[2],20) eq(heat(state()),20)',
 'the right to a war is certain enough: that war adds tension': 'go(9) QUIET=true at(84,46).first=4 note(4,2,Locale.Lookup(DENOUNCED),4,T-5) fire("PlayerTurnStarted",2) declare(4,2) fire("PlayerTurnStarted",3) eq(state().score[4],20)',
 'an ally that was called in, first in the list: only the attack itself counts, once': 'go(1) QUIET=true declare(2,4) declare(3,4) note(2,4,Locale.Lookup(WARTEXT.."_ALLY","Britain"),4) note(3,4,Locale.Lookup(WARTEXT),4) fire("PlayerTurnStarted",0) local s=state() eq(#s.wars,2) for _,w in ipairs(s.wars) do eq(w.teams[1],4) end eq(s.score[4],20) eq(heat(s),20) for _,w in ipairs(s.wars) do eq(w.uncounted,nil) end',
 'the teammate that declared the war gets the score': 'go(1) act(1,4) local s=state() eq(s.score[1],20) eq(s.score[0],nil)',
 'a save from 0.2 loads and plays on': 'go(1) act(0,4) local s=state() s.score,s.took,s.threat,s.against=nil,nil,nil,nil s.heat=130 PROP.RWAR_STATE=War.Pack(s) LOAD() go(2) s=state() eq(s.heat,nil) eq(heat(s),0) at(101,46).p=0 fire("CityConquered",0,4,9,101,46) eq(heat(state()),12) assert(not logged("ERROR"))',
 'the list beats whose turn it is': 'go(1) fire("PlayerTurnStarted",2) declare(4,2) fire("PlayerTurnStarted",3) eq(state().wars[1].teams[1],4)',
 'the list: an ally that was pulled in is no attacker': 'go(1) QUIET=true fire("PlayerTurnStarted",3) declare(3,4) note(3,4,Locale.Lookup(WARTEXT.."_ALLY","Norway"),4) fire("PlayerTurnStarted",4) eq(state().wars[1].teams[1],4)',
 'the list: its own declaration counts more than an attack on its ally': 'go(1) QUIET=true declare(2,3) note(2,3,Locale.Lookup(WARTEXT.."_ALLY","Norway"),3) note(2,3,Locale.Lookup(WARTEXT),2) note(2,3,Locale.Lookup(WARTEXT.."_ALLY","Norway"),3) fire("PlayerTurnStarted",4) eq(state().wars[1].teams[1],2)',
 'the list: other complaints and old wars say nothing about this one': 'go(5) QUIET=true fire("PlayerTurnStarted",2) declare(2,3) note(2,3,"Denounced",3) note(2,3,TEXT.FRIEND:gsub("{1}","Norway"),3) note(2,3,Locale.Lookup(WARTEXT),3,T-2) fire("PlayerTurnStarted",3) eq(state().wars[1].teams[1],2) assert(logged("it was its turn"))',
 'the list in another language, with the name in the middle': 'TEXT={LOC_DIPLO_GRIEVANCE_LOG_WAR_DECLARED="Krieg zwischen uns",LOC_DIPLO_GRIEVANCE_LOG_WAR_DECLARED_ALLY="Dem Partner {1} den Krieg erklärt"} go(1) QUIET=true fire("PlayerTurnStarted",3) declare(3,4) note(3,4,"Dem Partner Norwegen (100%) den Krieg erklärt",4) declare(2,0) note(2,0,"Krieg zwischen uns",2) fire("PlayerTurnStarted",4) for _,w in ipairs(state().wars) do assert(w.teams[1]==4 and w.teams[2]==3 or w.teams[1]==2 and w.teams[2]==1) end eq(#state().wars,2)',
 'the list: a war noticed one turn late': 'go(1) MUTE=true declare(4,3) T=T+1 fire("OnGameTurnStarted",T) eq(state().wars[1].teams[1],4)',
 'the list cannot be read: the old way, and the log says so': 'go(1) NOLIST=true act(3,4) eq(state().wars[1].teams[1],3) assert(logged("ERROR|who declared"))',
 'the list is missing or empty: the old way, no error': 'go(1) QUIET=true act(3,4) GRIEV={[2]={}} act(2,0) eq(#state().wars,2) eq(state().wars[1].teams[1],3) eq(state().wars[2].teams[1],2) assert(not logged("ERROR"))',
 # Wars without grievances: the list is silent. In each of them it is the defender's turn, so the old way would blame the wrong one
 'the right to a war: it wants its own city back': 'go(9) QUIET=true at(84,46).first=4 note(4,2,Locale.Lookup(DENOUNCED),4,T-5) fire("PlayerTurnStarted",2) declare(4,2) fire("PlayerTurnStarted",3) eq(state().wars[1].teams[1],4) assert(logged("only it had the right")) assert(not logged("ERROR"))',
 'the right to a war: a city of its friend': 'FRIENDS[34]=true go(9) QUIET=true at(84,46).first=3 note(4,2,Locale.Lookup(DENOUNCED),4,T-5) fire("PlayerTurnStarted",2) declare(4,2) fire("PlayerTurnStarted",3) eq(state().wars[1].teams[1],4)',
 'the right to a war: not for a city of a country that is no friend, nor without or too soon after denouncing': 'go(40) QUIET=true at(84,46).first=3 note(4,2,Locale.Lookup(DENOUNCED),4,T-5) fire("PlayerTurnStarted",2) declare(4,2) fire("PlayerTurnStarted",3) eq(state().wars[1].teams[1],2) for _,ago in ipairs({3,32,99}) do ATWAR={} PROP={} GRIEV={} LOAD() at(84,46).first=4 if ago<99 then note(4,2,Locale.Lookup(DENOUNCED),4,T-ago) end fire("PlayerTurnStarted",2) declare(4,2) fire("PlayerTurnStarted",3) eq(state().wars[1].teams[1],2) end',
 'the right to a war: both sides denounced, only one has a city to win back': 'go(9) QUIET=true at(84,46).first=4 note(4,2,Locale.Lookup(DENOUNCED),2,T-8) note(4,2,Locale.Lookup(DENOUNCED),4,T-5) fire("PlayerTurnStarted",2) declare(4,2) fire("PlayerTurnStarted",3) eq(state().wars[1].teams[1],4)',
 'the right to a war: both sides have it, so the old way': 'go(9) QUIET=true at(84,46).first=4 for _,c in ipairs(C) do if c.p==4 then c.first=2 end end note(4,2,Locale.Lookup(DENOUNCED),2,T-8) note(4,2,Locale.Lookup(DENOUNCED),4,T-5) fire("PlayerTurnStarted",4) declare(4,2) fire("PlayerTurnStarted",0) eq(state().wars[1].teams[1],4) assert(logged("it was its turn"))',
 'the right to a war: the protector of an attacked city-state': 'go(1) QUIET=true serbia(4,2) note(4,2,Locale.Lookup(CSTEXT,"Serbia"),2,T-1) fire("PlayerTurnStarted",2) declare(4,2) fire("PlayerTurnStarted",3) eq(state().wars[1].teams[1],4) assert(logged("only it had the right")) assert(not logged("ERROR"))',
 'the right to a war: a city-state of somebody else, or at peace again, or never attacked by the enemy': 'for _,c in ipairs({{3,2,1},{4,-1,1},{4,2}}) do ATWAR={} PROP={} GRIEV={} LOAD() go(1) QUIET=true serbia(c[1],c[2]) if c[3] then note(4,2,Locale.Lookup(CSTEXT,"Serbia"),2) end fire("PlayerTurnStarted",2) declare(4,2) fire("PlayerTurnStarted",3) eq(state().wars[1].teams[1],2) end',
 'a war from start to finish': PLAY + 'go(1) eq(war(0,2),false) eq(war(1,2),false) for _,w in ipairs(state().wars) do assert(w.id~=1) end assert(logged("|PEACE|") and logged("|RESULT|1|84:46|")) assert(not logged("ERROR"))',
 'loading a saved game goes on from the same place': PLAY + 'local before=PROP.RWAR_STATE GameEvents=nil LOAD() eq(PROP.RWAR_STATE,before) go(1) eq(war(0,2),false) assert(not logged("ERROR"))',
 'handing back fails: the war still ends, and the log says so': 'NOGIFT=true ' + PLAY + 'for i=1,9 do cmd(0,{Do="VOTE",War=1,Key="84:46",More=0}) end go(1) eq(war(0,2),false) assert(logged("ERROR|give"))',
 'a peace made outside our rules is noticed': 'go(1) declare(3,4) go(2) ATWAR={} go(1) eq(#state().wars,0) assert(logged("without a conference"))',
 'nonsense from the screen changes nothing': 'go(1) declare(0,2) go(1) local b=PROP.RWAR_STATE cmd(0,nil) cmd(0,{}) cmd(0,{Do="VOTE",War=9,Key="?"}) cmd(3,{Do="GOAL",War=1,Kind="UNITS",Target=2}) cmd(0,{Do="ANSWER",War=1,Yes=1}) cmd(0,{Do="NOGOAL",War=1,Kind="CITY",Target=2,X=1,Y=1}) cmd(0,{Do="DECLARED"}) eq(PROP.RWAR_STATE,b) assert(not logged("ERROR"))',
 'Britain and France join a war, and are noted as attackers': 'go(1) act(0,4) local s=state() hot(60,0,s) PROP.RWAR_STATE=War.Pack(s) LOAD() go(1) eq(war(3,0),true) eq(war(2,1),true) eq(#state().wars,3) assert(logged("|JOINED|2|CIVILIZATION_FRANCE|")) assert(not logged("ERROR")) eq(PROP.RWAR_ACTIVE,1) go(2) eq(#state().wars,3)',
 'the game refuses a declaration: tried again': 'REFUSE=true go(1) declare(0,4) go(1) local s=state() hot(60,0,s) PROP.RWAR_STATE=War.Pack(s) LOAD() go(2) eq(#state().wars,1) assert(logged("refused by the game")) REFUSE=false go(1) eq(#state().wars,3)',
 'the map option switches joining off': 'OPTION=false go(1) declare(0,4) go(1) local s=state() hot(200,0,s) PROP.RWAR_STATE=War.Pack(s) LOAD() go(9) eq(#state().wars,1)',
 'declared and fought in the same turn: nothing is lost': 'go(1) declare(0,2) at(84,46).p=0 fire("CityConquered",0,2,9,84,46) die(5) UNIT[6]={IsDead=function() return false end,IsDelayedDeath=function() return false end} fire("OnCombatOccurred",0,6,2,5) local w=state().wars[1] assert(w.taken["84:46"]) eq(w.points[0],1) eq(w.teams[1],1)',
 'who attacked: a computer, whichever comes first in the list (the list is silent)': 'QUIET=true go(1) act(4,2) eq(state().wars[1].teams[1],4) act(3,4) eq(state().wars[2].teams[1],3)',
 'who attacked when all play at once: the computer, unless a human reported it (the list is silent)': 'QUIET=true MUTE=true go(1) declare(2,0) go(1) eq(state().wars[1].teams[1],2) MUTE=false declare(0,4) go(1) eq(state().wars[2].teams[1],1)',
 'nobody pays more gold than there is': 'go(1) WarEngine.PayGold(2,0,500) eq(GOLD[2],0) eq(GOLD[0],190) WarEngine.PayGold(2,0,10) eq(GOLD[0],190)',
 'a double click acts once': 'go(1) act(0,2) for _,k in ipairs({{84,46},{82,50},{79,48}}) do cmd(0,{Do="GOAL",War=1,Kind="CITY",Target=2,X=k[1],Y=k[2]}) end local n=#state().wars[1].goals for i=1,2 do cmd(0,{Do="NOGOAL",War=1,Kind="CITY",Target=2,X=84,Y=46}) end eq(#state().wars[1].goals,n-1)',
 'two clicks on the same price buy one vote': PLAY + 'local a=#state().wars[1].conference.demands[1].votes[1] cmd(1,{Do="VOTE",War=1,Key="84:46",More=1,Votes=a-1}) eq(#state().wars[1].conference.demands[1].votes[1],a)',
 'a war first seen in a fight is saved at once': 'MUTE=true go(1) declare(0,2) fire("OnCombatOccurred",0,6,2,5) eq(#state().wars,1)',
 'attacked and declaring in the same turn: each war has its own attacker (the list is silent)': 'QUIET=true MUTE=true go(1) declare(2,0) MUTE=false declare(0,4) local s=state() eq(#s.wars,1) go(1) s=state() eq(s.wars[1].teams[1],1) eq(s.wars[2].teams[1],2)',
 'an error in the rules leaves the last good state': PLAY + 'local f=War.Returned War.Returned=function() error("test") end local b=state().wars[1].points[0] go(1) War.Returned=f eq(#state().wars[1].conference.demands>0,true) eq(state().wars[1].points[0],b) assert(logged("ERROR|rules")) go(1) for _,w in ipairs(state().wars) do assert(w.id~=1) end assert(logged("|RESULT|1|84:46|"))',
 'an occupied city stays loyal, also after the peace, and loyal to its first owner once it is back': 'go(1) act(0,2) local c=at(84,46) c.p=0 fire("CityConquered",0,2,9,84,46) eq(c.loyal,100) for i=1,30 do c.loyal=60 go(1) eq(c.loyal,100) end c.loyal=50 c.p=2 fire("CityConquered",2,0,9,84,46) eq(c.loyal,100) for i=1,9 do c.loyal=60 go(1) eq(c.loyal,100) end c.loyal=60 go(1) eq(c.loyal,60) assert(not logged("ERROR"))',
 'an occupied city is filled up again after its holder\'s turn has begun': 'go(1) act(0,2) local c=at(84,46) c.p=0 fire("CityConquered",0,2,9,84,46) c.loyal=79 fire("PlayerTurnStartComplete",0) eq(c.loyal,100)',
 'a city that is nobody\'s or gone is left alone': 'TEAM[62]=62 Players[62]={GetTeam=function() return 62 end,IsMajor=function() return false end} go(1) act(0,2) local c=at(84,46) c.p=0 fire("CityConquered",0,2,9,84,46) c.p=62 c.loyal=7 go(1) eq(c.loyal,7) eq(next(state().loyal),nil) at(82,50).p=0 fire("CityConquered",0,2,9,82,50) at(82,50).x=1 go(1) eq(next(state().loyal),nil) assert(not logged("ERROR"))',
 'no loyalty: every city of every country is full each turn, also without a war': 'SWITCH={RWAR_CRISIS=0,RWAR_NOLOYALTY=1} PROP={} LOAD() for t=1,30 do for _,c in ipairs(C) do c.loyal=40 end go(1) for _,c in ipairs(C) do eq(c.loyal,100) end end eq(state().on,nil,"the four parts stay off") assert(not logged("ERROR"))',
 'no loyalty: only the country whose turn has begun is filled up then, and a captured city at once': 'SWITCH={RWAR_CRISIS=0,RWAR_NOLOYALTY=true} PROP={} LOAD() go(1) for _,c in ipairs(C) do c.loyal=40 end fire("PlayerTurnStartComplete",2) for _,c in ipairs(C) do eq(c.loyal,c.p==2 and 100 or 40) end act(0,2) local c=at(84,46) c.p=0 fire("CityConquered",0,2,9,84,46) eq(c.loyal,100) c.loyal=50 c.p=2 fire("CityConquered",2,0,9,84,46) for i=1,15 do c.loyal=60 go(1) eq(c.loyal,100) end assert(not logged("ERROR"))',
 'no loyalty: a city that belongs to no country is left alone': 'SWITCH={RWAR_CRISIS=0,RWAR_NOLOYALTY=1} PROP={} LOAD() TEAM[62]=62 Players[62]={GetTeam=function() return 62 end,IsMajor=function() return false end} go(1) local c=at(84,46) c.p=62 c.loyal=7 go(3) eq(c.loyal,7) assert(not logged("ERROR"))',
 'no loyalty: on without a value, off when switched off, kept in a save, and never on in an older save': 'local function try(v) SWITCH={RWAR_CRISIS=0,RWAR_NOLOYALTY=v} PROP={} LOAD() go(1) return state().noloyalty end eq(try(nil),true) eq(try(1),true) eq(try(true),true) eq(try(0),nil) eq(try(false),nil) local c=C[1] c.loyal=40 go(1) eq(c.loyal,40) try(1) SWITCH=OFF LOAD() c.loyal=40 go(1) eq(c.loyal,100) SWITCH={} PROP={RWAR_STATE=War.Pack(War.New())} LOAD() c.loyal=40 go(1) eq(c.loyal,40) assert(not logged("ERROR"))',
 'a save from before the occupied status still works': 'go(1) act(0,2) local s=state() s.loyal=nil PROP.RWAR_STATE=War.Pack(s) LOAD() go(1) at(84,46).p=0 fire("CityConquered",0,2,9,84,46) eq(at(84,46).loyal,100) assert(not logged("ERROR"))',
 'Germany calls a computer Italy: a war of its own, no extra tension, once': FRIENDS + 'act(0,4) local h=heat(state()) eq(war(1,4),false) cmd(0,{Do="HELP",War=1}) cmd(0,{Do="HELP",War=1}) eq(war(1,4),true) local s=state() eq(#s.wars,2) eq(s.wars[2].teams[1],5) eq(s.wars[2].helps,1) eq(s.wars[2].defends,false) eq(heat(s),h) assert(logged("|HELPS|2|CIVILIZATION_ROME|CIVILIZATION_RWW_POLAND")) assert(not logged("ERROR"))',
 'nobody else can call Italy, and Italy does not come when it is tired': FRIENDS + 'act(0,4) cmd(2,{Do="HELP",War=1}) cmd(4,{Do="HELP",War=1}) eq(war(1,4),false) local s=state() s.fat[1]=50 PROP.RWAR_STATE=War.Pack(s) LOAD() cmd(0,{Do="HELP",War=1}) eq(war(1,4),false) assert(not logged("ERROR"))',
 'the map script lets one country attack Germany and Italy between turns: neither is blamed (the list is silent)': 'QUIET=true ' + FRIENDS + 'T=T+1 declare(4,0) declare(4,1) fire("OnGameTurnStarted",T) local s=state() eq(#s.wars,2) for _,w in ipairs(s.wars) do eq(w.who[1],4) end assert(not logged("ERROR"))',
 'the same between computer countries only (the list is silent)': 'QUIET=true go(1) TEAM[3]=9 T=T+1 declare(4,2) declare(4,3) fire("OnGameTurnStarted",T) for _,w in ipairs(state().wars) do eq(w.who[1],4) end eq(#state().wars,2)',
 'Italy declares war on the enemy of Germany the normal way: that is help, without more tension': FRIENDS + 'act(0,4) local h=heat(state()) act(1,4) local s=state() eq(#s.wars,2) eq(s.wars[2].helps,1) eq(heat(s),h) act(1,3) eq(state().wars[3].helps,nil)',
 'a human Italy decides alone': FRIENDS + 'HUM[1]=true act(0,4) cmd(0,{Do="HELP",War=1}) eq(war(1,4),false) go(6) eq(war(1,4),false) cmd(1,{Do="HELP",War=1}) eq(war(1,4),true) eq(#state().wars,2)',
 'helping a friend who was attacked makes nobody join': FRIENDS + 'act(4,0) local s=state() hot(100,0,s) PROP.RWAR_STATE=War.Pack(s) LOAD() cmd(0,{Do="HELP",War=1}) eq(state().wars[2].defends,true) go(8) eq(war(2,1),false) eq(war(3,0),false) eq(war(3,1),false)',
 'helping a friend who attacked: the others join against the main threat alone': FRIENDS + 'act(0,4) cmd(0,{Do="HELP",War=1}) local s=state() hot(60,0,s) PROP.RWAR_STATE=War.Pack(s) LOAD() go(1) eq(war(3,0),true) eq(war(2,0),true) eq(war(3,1),false) eq(war(2,1),false)',
 'two computer friends help each other once the goals are fixed': FRIENDS + 'HUM[0]=false act(0,4) go(2) eq(war(1,4),false) go(3) eq(war(1,4),true) assert(not logged("ERROR"))',
 'the game refuses the friend\'s declaration: nothing is noted': FRIENDS + 'act(0,4) REFUSE=true cmd(0,{Do="HELP",War=1}) eq(#state().wars,1) REFUSE=false cmd(0,{Do="HELP",War=1}) eq(#state().wars,2)',
 'friends at war with each other do not help': FRIENDS + 'act(0,1) act(0,4) cmd(0,{Do="HELP",War=2}) eq(war(1,4),false)',
 'everybody on a joint side gets gold for what they did': PLAY + 'at(82,50).p=1 fire("CityConquered",1,2,99,82,50) go(1) local w=state().wars local a,b=GOLD[0],GOLD[1] assert(logged("|SPOILS|1|CIVILIZATION_GERMANY|250"),table.concat(LOG,"\\n")) assert(not logged("|SPOILS|1|CIVILIZATION_ROME")) assert(not logged("|SPOILS|1|CIVILIZATION_FRANCE")) assert(not logged("ERROR"))',
 'a friend that came to help and the one it helped both get gold; so does their enemy, once others fight on its side': FRIENDS + 'act(0,4) cmd(0,{Do="HELP",War=1}) die(5) UNIT[6]={IsDead=function() return false end,IsDelayedDeath=function() return false end} for i=1,3 do fire("OnCombatOccurred",1,6,4,5) end for i=1,2 do fire("OnCombatOccurred",0,6,4,5) end at(101,46).p=1 fire("CityConquered",1,4,9,101,46) at(101,46).p=4 fire("CityConquered",4,1,9,101,46) at(101,46).p=1 fire("CityConquered",1,4,9,101,46) local s=state() hot(60,1,s) PROP.RWAR_STATE=War.Pack(s) LOAD() go(11) cmd(0,{Do="ASK",War=1,Free=1}) go(6) assert(logged("|SPOILS|1|CIVILIZATION_GERMANY|20"),table.concat(LOG,"\\n")) assert(logged("|SPOILS|2|CIVILIZATION_ROME|80")) assert(logged("|SPOILS|2|CIVILIZATION_RWW_POLAND|50")) assert(not logged("ERROR"))',
 'whoever fights the same enemy fights together, also when the enemy joined by itself; two enemies of different countries do not': FRIENDS + 'local s=state() hot(60,0,s) PROP.RWAR_STATE=War.Pack(s) LOAD() act(0,4) go(1) eq(war(2,0),true) eq(war(3,0),true) s=state() local n=0 for _,w in ipairs(s.wars) do if w.teams[2]==1 then n=n+1 eq(w.together[1],true) eq(w.together[2],nil) end end eq(n,2) assert(not logged("ERROR"))',
 'a war against one country alone brings no gold': FRIENDS + 'act(0,4) at(101,46).p=0 fire("CityConquered",0,4,9,101,46) go(11) cmd(0,{Do="ASK",War=1,Free=1}) go(6) eq(war(0,4),false) assert(not logged("|SPOILS|")) assert(not logged("ERROR"))',
 'the gold for one country has a limit': FRIENDS + 'act(0,4) cmd(0,{Do="HELP",War=1}) die(5) UNIT[6]={IsDead=function() return false end,IsDelayedDeath=function() return false end} for i=1,90 do fire("OnCombatOccurred",1,6,4,5) end go(20) assert(logged("|SPOILS|2|CIVILIZATION_ROME|300"))',
 'when the friend has peace, the helper gets out too': FRIENDS + 'act(0,4) cmd(0,{Do="HELP",War=1}) go(11) cmd(0,{Do="ASK",War=1,Free=1}) go(2) eq(war(0,4),false) eq(war(1,4),true) go(3) eq(war(1,4),false) assert(not logged("ERROR"))',
 'a country is wiped out: the script lets the rules settle it': 'go(1) act(0,4) local h for _,k in ipairs({{104,50},{101,46}}) do at(k[1],k[2]).p=0 fire("CityConquered",0,4,9,k[1],k[2]) end DEAD[4]=true h=heat(state()) fire("PlayerTurnStarted",2) go(1) assert(logged("|OVER|")) eq(heat(state()),h+32) assert(not logged("ERROR"))',
}
# The strength of a push is written twice: for the game in the SQL, for the screen in Lua.
_sql = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ReliveWar', 'Data', 'ReliveWar.sql'), encoding='utf-8').read()
assert re.findall(r"'Amount', '(\d+)'", _sql) == re.findall(r'PUSH_STRENGTH = (\d+)', read('Scripts', 'ReliveWarHome.lua')), 'the push has two different strengths'
# ===== The parts that can be switched on, in the same pretend game. army(p, n): n units of strength 40
PARTS_ON = '''SWITCH={RWAR_CRISIS=1,RWAR_HOME=1,RWAR_AMBITION=true,RWAR_REVENGE=1} for p=0,4 do GOLD[p]=1000 end
function army(p,n) ARMY[p]={} for i=1,n do local a=0 ARMY[p][i]={GetType=function() return 1 end,GetDamage=function() return 0 end,bonus=function() return a end,GetAbility=function() return {GetAbilityCount=function(_,k) assert(k=="ABILITY_RWAR_PUSH") return a end,ChangeAbilityCount=function(_,_,n) a=a+n end} end} end end
for p=0,4 do army(p,2) end LOAD() '''
part_tests = {
 'a new game notes which parts are on, an old save keeps them off': PARTS_ON + 'go(1) assert(War.On(state(),"crisis") and War.On(state(),"revenge")) PROP={RWAR_STATE=War.Pack(War.New())} LOAD() go(2) eq(state().on,nil) eq(state().origin,nil) SWITCH=OFF PROP={} LOAD() go(1) eq(state().on,nil) SWITCH={} PROP={} LOAD() go(1) for _,p in ipairs({"crisis","home","ambition","revenge"}) do eq(state().on[p],true,"a setup without the checkboxes: "..p) end SWITCH={RWAR_CRISIS=true,RWAR_REVENGE=1,RWAR_AMBITION=false} PROP={} LOAD() go(1) eq(state().on.crisis,true) eq(state().on.revenge,true) eq(state().on.home,nil,"one box without a value") eq(state().on.ambition,nil)',
 'a demand that works: the city changes hands, stays loyal, and Britain and France are alarmed': PARTS_ON + 'go(17) army(0,20) go(1) eq(state().power[0],800) cmd(0,{Do="DEMAND",X=101,Y=46}) eq(at(101,46).p,4) go(1) eq(at(101,46).p,0) eq(at(101,46).loyal,100) assert(logged("|CEDE|101:46|")) eq(state().revenge.claims["101:46"].by,4) assert(not logged("ERROR"),table.concat(LOG,"\\n"))',
 'the game refuses the handover: nothing is counted, and it is tried again': PARTS_ON + 'go(17) army(0,20) go(1) cmd(0,{Do="DEMAND",X=101,Y=46}) NOGIFT=true local h=heat(state()) go(2) eq(at(101,46).p,4) eq(state().truce["1:4"],nil) NOGIFT=false go(1) eq(at(101,46).p,0) assert(state().truce["1:4"])',
 'a refused demand and a war, also when the game needs time': PARTS_ON + 'go(18) cmd(0,{Do="DEMAND",X=101,Y=46}) local id=War.Crises(state())[1].id REFUSE=true cmd(1,{Do="FIGHT",Id=id}) eq(war(0,4),false) go(2) eq(#state().wars,0) REFUSE=false go(1) eq(war(0,4),true) eq(#state().wars,1) eq(#War.Crises(state()),0) assert(not logged("ERROR"))',
 'joining a friend against a country that refused a demand is a war of its own too': PARTS_ON + 'TEAM[1]=9 LOAD() go(18) cmd(0,{Do="DEMAND",X=101,Y=46}) act(4,1) local s=state() eq(#War.Crises(s),1) local h=heat(s) MUTE=true cmd(0,{Do="HELP",War=s.wars[1].id}) eq(war(0,4),true) local w=War.Between(state(),world,0,4) eq(w.helps,nil) eq(w.defends,nil) eq(heat(state()),h+20)',
 'building a claim costs what the technology says': PARTS_ON + 'go(1) table.insert(C,{x=95,y=54,p=4}) TECH.TECH_RWW_WAR_ENGINEERING=true cmd(0,{Do="CLAIM",X=95,Y=54}) eq(GOLD[0],600) cmd(0,{Do="CLAIM",X=95,Y=54}) eq(GOLD[0],600) go(11) TECH.TECH_RWW_MILITARY_TRAINING=true eq(world.ClaimPrice and world.ClaimPrice(0) or 1000,1000)',
 'a push for victory gives every unit the bonus, new ones too, and takes it away again': PARTS_ON + 'go(1) declare(0,4) go(1) go(15) cmd(0,{Do="MEASURE",Kind="PUSH"}) eq(ARMY[0][1].bonus(),1) eq(ARMY[1][1].bonus(),0) table.insert(ARMY[0],(function() army(3,1) local u=ARMY[3][1] ARMY[3]={} return u end)()) go(1) eq(ARMY[0][3].bonus(),1) go(10) eq(ARMY[0][1].bonus(),0) eq(ARMY[0][3].bonus(),0) assert(not logged("ERROR"),table.concat(LOG,"\\n"))',
 'rationing is paid from the treasury': PARTS_ON + 'go(1) declare(0,4) go(16) cmd(0,{Do="MEASURE",Kind="RATION"}) eq(GOLD[0],990) go(1) eq(GOLD[0],980)',
 'a war after a refused demand is its own war, also if a friend fights there': PARTS_ON + 'TEAM[1]=9 LOAD() go(18) cmd(0,{Do="DEMAND",X=101,Y=46}) act(4,1) local s=state() if #War.Crises(s)>0 then local h=heat(s) MUTE=true cmd(0,{Do="FIGHT",Id=War.Crises(s)[1].id}) eq(war(0,4),true) local w=War.Between(state(),world,0,4) eq(w.helps,nil) eq(w.defends,nil) eq(heat(state()),h+20) else error("no crisis") end',
 'a unit that is ready at the start of the own turn gets the bonus': PARTS_ON + 'go(1) declare(0,4) go(16) cmd(0,{Do="MEASURE",Kind="PUSH"}) army(3,1) table.insert(ARMY[0],ARMY[3][1]) ARMY[3]={} fire("PlayerTurnStartComplete",0) eq(ARMY[0][3].bonus(),1)',
 'nonsense for the parts changes nothing': PARTS_ON + 'go(18) local b=PROP.RWAR_STATE for _,n in ipairs({"DEMAND","CLAIM","YIELD","REFUSE","FIGHT","BACKDOWN","MEASURE","AMBITION"}) do cmd(0,{Do=n}) cmd(0,{Do=n,X="a",Y=1.5,Id="x",Kind=7,Key=9}) cmd(3,{Do=n,X=1,Y=1,Id=99,Kind="?",Key="?"}) end eq(PROP.RWAR_STATE,b) assert(not logged("ERROR"),table.concat(LOG,"\\n"))',
 'an error in a part leaves the last good state': PARTS_ON + 'go(18) local b=PROP.RWAR_STATE local f=War.Commands.DEMAND.f War.Commands.DEMAND.f=function(s) hot(77,0,s) error("test") end cmd(0,{Do="DEMAND",X=101,Y=46}) War.Commands.DEMAND.f=f eq(PROP.RWAR_STATE,b) assert(logged("ERROR|DEMAND"))',
 'choosing an ambition never shows in the log': PARTS_ON + 'go(1) local key=War.AmbitionOffers(state(),world,0)[1].key LOG={} cmd(0,{Do="AMBITION",Key=key}) eq(War.Ambition(state(),0),key) assert(not logged(key))',
}
# ===== The screen, with pretend controls. Clicking sends the command through the pretend game.
SCREEN = r'''
local function control(name) return {name=name,hidden=false,kids={},SetHide=function(s,v) s.hidden=v end,IsHidden=function(s) return s.hidden end,SetText=function(s,t) assert(type(t)=="string") s.text=t end,SetDisabled=function(s,v) s.off=v end,
 RegisterCallback=function(s,_,f) s.click=f end,GetScrollValue=function(s) return s.at or 0 end,SetScrollValue=function(s,v) s.at=v end,DestroyAllChildren=function(s) s.kids={} end,CalculateSize=function() end} end
Controls=setmetatable({},{__index=function(t,k) local c=control(k) rawset(t,k,c) return c end}) Controls.Window.hidden=true
Mouse={eLClick=1} KeyEvents={KeyUp=1} Keys={VK_ESCAPE=27} LuaEvents={DiplomacyActionView_HideIngameUI={Add=function(f) HIDE=f end},DiplomacyActionView_ShowIngameUI={Add=function(f) SHOW=f end}}
Events={DiplomacyDeclareWar={Add=function(f) WARNEWS=f end}} PlayerOperations={EXECUTE_SCRIPT=1} ME=0 Game.GetLocalPlayer=function() return ME end
UI={RequestPlayerOperation=function(p,o,t) assert(o==1) for k,v in pairs(t) do assert(type(v)=="string" or type(v)=="number",k) end local ui=UI_NOW UI_NOW=nil fire(t.OnStart,p,t) UI_NOW=ui end}
ContextPtr={SetHide=function(_,v) AWAKE=not v end,SetInputHandler=function(_,f) INPUT=f end,SetUpdate=function(_,f) UPDATE=f end,BuildInstanceForControl=function(_,n,c,parent) assert(PARTS[n],n) for _,id in ipairs(PARTS[n]) do c[id]=control(id) if id:find("Button") then c[id].hidden=true end end c.kind=n table.insert(parent.kids,c) end}
Locale={Lookup=function(t) assert(type(t)=="string") return t end} PlayersVisibility=setmetatable({},{__index=function() return {IsRevealed=function(_,x,y) return not (HIDDEN and HIDDEN[x..":"..y]) end} end})
local SHORT={[0]="Germany","Italy","France","Britain","Poland"} for p=0,4 do PlayerConfigurations[p].GetCivilizationShortDescription=function() return SHORT[p] end end
local CN={["92:54"]="Berlin",["89:45"]="Munich",["89:30"]="Rome",["86:40"]="Milan",["79:48"]="Paris",["84:46"]="Nancy",["82:50"]="Lille",["78:36"]="Marseille",["75:57"]="London",["72:61"]="Liverpool",["104:50"]="Warsaw",["101:46"]="Krakow"}
local old=CityManager.GetCityAt CityManager.GetCityAt=function(x,y) local c=old(x,y) if c then c.GetName=function() return CN[x..":"..y] end end return c end
function look() if AWAKE then UI_NOW=true UPDATE(1) UI_NOW=nil end assert(not logged("RWAR_UI|ERROR") and not logged("RWAR|ERROR|screen"),LOG[#LOG]) end      -- UI_NOW: only what the screen of the real game can call
function text() local o={} for _,r in ipairs(Controls.Rows.kids) do o[#o+1]=r.Text.text end return table.concat(o,"\\n") end
function press(label,row) for _,r in ipairs(Controls.Rows.kids) do if not row or r.Text.text:find(row,1,true) then for i=1,2 do local b=r["Button"..i] if b and not b.hidden and b.text:find(label,1,true)==1 and not b.off then b.click() look() return true end end end end return false end
function dump() local o={} for _,r in ipairs(Controls.Rows.kids) do local b={} for i=1,2 do local x=r["Button"..i] if x and not x.hidden then b[#b+1]=(x.off and "-" or "+")..x.text end end o[#o+1]=(r.kind=="TitleRow" and "T" or "R").."\\t"..r.Text.text.."\\t"..table.concat(b,"|") end return table.concat(o,"\\n") end
'''
FIGHT = r'''
go(1) act(0,2) look() eq(Controls.OpenButton.text,"War (1)") assert(press("Add goal","Capture Nancy")) assert(press("Add goal","Capture Lille")) assert(press("Add goal","Destroy 8 units")) eq(Controls.OpenButton.text,"War") GOALS=dump()
go(3) die(5) UNIT[6]={IsDead=function() return false end,IsDelayedDeath=function() return false end}
for i=1,6 do fire("OnCombatOccurred",0,6,2,5) end for i=1,7 do fire("OnCombatOccurred",2,6,0,5) end
for _,c in ipairs({{84,46},{82,50}}) do at(c[1],c[2]).p=0 fire("CityConquered",0,2,9,c[1],c[2]) end go(7)
'''
CONFER = FIGHT + 'for i=1,8 do fire("OnCombatOccurred",0,6,2,5) end go(1) look() if not state().wars[1].conference then assert(press("Ask")) go(1) end assert(state().wars[1].conference,"no conference") look()\n'
screen_tests = {
 'choosing and removing goals by clicking': 'go(1) act(0,2) look() assert(press("Add goal","Capture Paris (capital), worth 40")) assert(not text():find("Capture Paris")) assert(press("Remove","capture Paris")) assert(text():find("Capture Paris")) go(3) look() assert(not press("Add goal"))',
 'cities you have not seen are not listed': 'HIDDEN={["84:46"]=true} go(1) act(0,2) look() assert(not text():find("Capture Nancy")) assert(text():find("Capture Lille"))',
 'the window opens by itself for a conference, once': CONFER + 'eq(Controls.Window.hidden,false) Controls.CloseButton.click() press("Vote") eq(Controls.Window.hidden,true)',
 'the vote button stays in the same place': CONFER + 'assert(press("Vote (10)","demand Nancy")) for _,r in ipairs(Controls.Rows.kids) do if r.Text.text:find("demand Nancy",1,true) then eq(r.Button1.text,"Take back") eq(r.Button2.text,"Vote (20)") return end end error("no row")',
 'a country wiped out during its conference': CONFER + 'for _,c in ipairs(C) do if c.p==2 then c.p=0 fire("CityConquered",0,2,9,c.x,c.y) end end DEAD[2]=true go(1) look() for _,w in ipairs(state().wars) do assert(not w.conference,"conference still open") end assert(text():find("France is destroyed, so its war",1,true),text()) go(1) look()',
 'voting, taking back and giving back by clicking': CONFER + 'assert(press("Vote (10)","demand Nancy")) assert(press("Vote (20)","demand Nancy")) assert(press("Take back","demand Nancy")) assert(press("Vote (20)","demand Nancy")) assert(press("Give back","Lille")) VOTES=dump() local before=heat(state()) go(1) look() eq(heat(state()),before-12,"returning Lille did not lower tension at once") eq(war(0,2),false) eq(at(82,50).p,2) assert(text():find("This turn")) assert(text():find("You gave Lille back to France (",1,true),text())',
 "the enemy's points and votes never show during a conference": CONFER + 'for _,l in ipairs(Controls.Rows.kids) do if l.Text.text:find("Enemy.  France",1,true) then assert(not l.Text.text:find("point"),l.Text.text) end end local before=text() local s=state() local d=s.wars[1].conference.demands for _,x in ipairs(d) do local e=x.votes[2] for i=1,3 do table.insert(e,2) end end PROP.RWAR_STATE=War.Pack(s) look() eq(text(),before)',
 'a request from the enemy waits quietly and can be refused': 'go(1) act(2,0) go(3) UNIT[6]={IsDead=function() return false end,IsDelayedDeath=function() return false end} die(5) for i=1,20 do fire("OnCombatOccurred",0,6,2,5) end go(9) look() eq(Controls.Window.hidden,true) eq(Controls.OpenButton.text,"War (1)") assert(press("Refuse","France asks")) eq(Controls.OpenButton.text,"War")',
 'the buddy sees the same war': FIGHT + 'ME=1 look() assert(text():find("You: 0 points")) assert(text():find("Germany: ")) assert(not press("Remove"))',
 'demanding nothing: no votes on your own city': FIGHT + 'look() assert(text():find("You give back Lille and Nancy",1,true) or text():find("You give back Nancy and Lille",1,true),text()) assert(press("Offer peace")) assert(text():find("The conference opens at the start of the next turn",1,true)) go(1) assert(state().wars[1].conference) look() assert(text():find("goes back: you offered peace")) assert(not press("Vote","You demand"))',
 'your own side is listed first, also when you were attacked': 'go(1) act(2,0) look() local t=text() assert(t:find("Your side",1,true)<t:find("Enemy.",1,true),t)',
 'your own declaration is reported and shows at once': 'MUTE=true go(1) declare(0,2) WARNEWS(2,1) eq(#state().wars,0) WARNEWS(0,2) look() eq(state().wars[1].teams[1],1) assert(text():find("0 of 5",1,true),text())',
 'world tension and who joins next': 'go(1) look() assert(text():find("World tension: 0 of 100.\\\\nNo country is the main threat. That takes a score of 15 and a lead of 5. If the main threat attacks a country, France and Britain join against it at 20.",1,true),text()) act(0,4) local s=state() hot(60,0,s) PROP.RWAR_STATE=War.Pack(s) LOAD() go(1) look() assert(text():find("Britain joined the war against you and Italy",1,true),text()) assert(not text():find("At 20"))',
 'the main threat is announced, whichever country it is, and shown with all scores': 'go(1) Controls.CloseButton.click() act(2,4) local s=state() s.score={[2]=50,[3]=21} PROP.RWAR_STATE=War.Pack(s) LOAD() look() Controls.CloseButton.click() go(1) look() eq(Controls.Window.hidden,false) local t=text() assert(t:find("World tension: 35 of 100. Caused by France 25, Britain 10.",1,true),t) assert(t:find("Main threat: France.",1,true),t) assert(t:find("France is now the main threat to world peace.",1,true),t) assert(t:find("Britain joined the war against France",1,true),t) ME=1 look() s=state() s.score={[1]=90} s.threat=1 s.wars={} PROP.RWAR_STATE=War.Pack(s) look() t=text() assert(t:find("Main threat: you. If Germany and you attack a country, France and Britain join against your side at 20.",1,true),t)',
 'a save from 0.2 on the screen, before the script has saved again': 'go(1) act(0,4) local s=state() s.score,s.took=nil,nil s.heat=90 PROP.RWAR_STATE=War.Pack(s) look() assert(text():find("World tension: 0 of 100.",1,true),text())',
 'not at war': 'go(1) look() assert(text():find("You are not at war"))  eq(Controls.OpenButton.text,"War")',
 'hidden while talking to a leader, and Escape closes the window': 'go(1) look() Controls.OpenButton.click() eq(Controls.Window.hidden,false) eq(INPUT(1,27),true) eq(Controls.Window.hidden,true) eq(INPUT(1,27),false) HIDE() eq(Controls.OpenButton.hidden,true) SHOW() look() eq(Controls.OpenButton.hidden,false)',
 'an open conference comes first, and a joining country opens the window': FIGHT + 'Controls.CloseButton.click() declare(4,0) look() press("Offer peace","demand nothing") go(1) look() local t=text() assert(t:find("War with France",1,true)<t:find("War with Poland",1,true)) Controls.CloseButton.click() local s=state() War.Begin(s,world,3,0,true) PROP.RWAR_STATE=War.Pack(s) look() eq(Controls.Window.hidden,false) assert(text():find("This turn",1,true)<text():find("War with",1,true))',
 'the list stays where it was after a click': CONFER + 'Controls.Scroll.at=0.7 assert(press("Vote")) eq(Controls.Scroll.at,0.7)',
 'a city handed back in the middle of a war is not listed as occupied': 'go(1) act(0,2) at(84,46).p=0 fire("CityConquered",0,2,9,84,46) at(84,46).p=2 look() assert(not text():find("Occupied by",1,true),text())',
 'the screen lists occupied cities': 'go(1) act(0,2) at(84,46).p=0 fire("CityConquered",0,2,9,84,46) at(89,30).p=2 fire("CityConquered",2,1,9,89,30) look() assert(text():find("Occupied by your side: Nancy.",1,true),text()) assert(text():find("Occupied by the enemy: Rome.",1,true),text())',
 'the screen shows what each contributed': 'go(1) act(0,2) at(84,46).p=1 fire("CityConquered",1,2,9,84,46) look() assert(text():find("at the peace: you 0 (0 gold), Italy 5 (50 gold).",1,true),text())',
 'calling Italy by clicking': 'TEAM[1]=5 HUM[1]=false go(1) act(0,4) look() assert(press("Call","Italy can join on your side"),text()) look() eq(war(1,4),true) assert(text():find("Italy joined the war against Poland",1,true),text()) eq(press("Call"),false)',
 'Italy joins by clicking on its own screen': 'TEAM[1]=5 ME=1 go(1) act(0,4) look() assert(text():find("War between Germany and Poland",1,true),text()) assert(press("Join","on the side of Germany"),text()) look() eq(war(1,4),true) assert(text():find("War with Poland",1,true),text())',
 'the screen says when a truce stops holding a country back': 'DEAD[3]=true DEAD[4]=true ' + CONFER + 'go(1) look() eq(#state().wars,0) local peace=T DEAD[4]=nil go(1) act(0,4) look() local want="France can join the war against you and Italy from turn "..(peace+10)..", when its truce ends." assert(text():find(want,1,true),text()) for t=T+1,peace+9 do go(1) eq(war(0,2),false) end go(1) eq(war(0,2),true) look() assert(not text():find("truce ends",1,true),text())',
 'the screen names who will soon join, and against whom': 'go(1) act(0,4) for _,k in ipairs({{104,50},{101,46}}) do at(k[1],k[2]).p=0 fire("CityConquered",0,4,9,k[1],k[2]) end DEAD[4]=true go(1) act(0,2) look() assert(text():find(" Britain will soon join the war against you and Italy.",1,true) and not text():find("France and Britain will soon join",1,true),text())',
 'the screen explains the price of wiping out and who would join': 'go(1) look() assert(text():find("If the main threat attacks a country, France and Britain join against it at 20.",1,true),text()) act(0,4) at(101,46).p=0 fire("CityConquered",0,4,9,101,46) fire("OnGameTurnStarted",T) look() assert(text():find("Caused by you 16.",1,true),text()) assert(text():find("At 20, France and Britain join the war against you and Italy.",1,true),text()) at(104,50).p=0 fire("CityConquered",0,4,9,104,50) DEAD[4]=true go(1) look() assert(text():find("Poland is destroyed, so its war with you and Italy ends without a conference. Keeping 2 captured cities raised world tension by 16.",1,true),text())',
 'an offer to a country that joined names the fatigue it needs': 'go(1) act(0,4) local s=state() War.Begin(s,world,3,0,true) PROP.RWAR_STATE=War.Pack(s) LOAD() declare(3,0) go(10) look() assert(text():find("joined because of world tension agrees from 25 fatigue",1,true),text())',
}
part_screens = {
 'with the parts off the screen says what it always said': 'go(1) look() local t=text() assert(not t:find("ambition",1,true) and not t:find("claim",1,true) and not t:find("Needs your answer",1,true),t)',
 'picking an ambition by clicking': PARTS_ON + 'go(1) look() eq(Controls.OpenButton.text,"War (1)") assert(text():find("Needs your answer",1,true)) assert(press("Choose"),text()) eq(Controls.OpenButton.text,"War") assert(text():find("Your ambition: ",1,true),text()) ME=1 look() assert(text():find("Germany (your teammate): ",1,true),text()) ME=2 look() assert(not text():find("Germany (",1,true),text())',
 'a demand from claim to war by clicking': PARTS_ON + 'go(1) look() assert(text():find("Krakow (Poland): your historic claim. No demand now: demands start on turn 18.",1,true),text()) go(16) army(4,6) go(1) look() assert(text():find("Poland will refuse.",1,true),text()) CLAIMS=dump() assert(press("Demand","Krakow")) assert(text():find("Poland refuses to give up Krakow. 3 turns left to declare war",1,true),text()) DECIDE=dump() assert(press("Declare war","Krakow")) eq(war(0,4),true) assert(text():find("You went to war with Poland over Krakow",1,true),text())',
 'backing down by clicking': PARTS_ON + 'go(18) look() press("Demand","Krakow") assert(press("Back down","Krakow")) assert(text():find("You backed down over Krakow",1,true),text()) assert(text():find("No demand now: you backed down; possible from turn "..(T+30),1,true),text())',
 'a demand against you opens the window, and either teammate can answer': PARTS_ON + 'go(18) local s=state() s.revenge={claims={["86:40"]={by=2,x=86,y=40,ends=T+40}},was={}} PROP.RWAR_STATE=War.Pack(s) LOAD() look() Controls.CloseButton.click() cmd(2,{Do="DEMAND",X=86,Y=40}) look() eq(Controls.Window.hidden,false) assert(text():find("France demands Milan from Italy. 3 turns left.",1,true),text()) assert(press("Give in","Milan")) go(1) look() eq(at(86,40).p,2) assert(text():find("France got Milan from Italy without a war",1,true),text())',
 'measures by clicking': PARTS_ON + 'go(1) declare(0,4) go(1) look() assert(text():find("From 25 fatigue, or after 15 turns of war",1,true),text()) go(15) look() HOME=dump() assert(press("Start","Push for victory"),text()) assert(text():find("You: push for victory, 10 turns left.",1,true),text()) eq(press("Start","Ration"),false) ME=1 look() assert(text():find("Germany: push for victory",1,true),text())',
 'seeking peace: talks that come cannot be refused': PARTS_ON + 'go(1) act(4,0) go(16) cmd(0,{Do="MEASURE",Kind="PEACE"}) local s=state() s.wars[1].agreed=nil s.wars[1].conference=nil s.wars[1].asks={{by=4,turn=T}} PROP.RWAR_STATE=War.Pack(s) LOAD() look() assert(text():find("Your side seeks peace, so it can\'t refuse",1,true),text()) eq(press("Refuse"),false) assert(press("Accept","Poland asks"))',
 'who protects whom, and who wants revenge': PARTS_ON + 'go(17) army(0,20) go(1) cmd(0,{Do="DEMAND",X=101,Y=46}) at(86,40).p=2 go(1) look() assert(text():find("Poland wants Krakow back. If your side is the main threat and attacks a country, it joins against you from 20 tension.",1,true),text())',
 'who protects: an ally of the attacker is left out, and a player decides alone': PARTS_ON + 'go(17) local s=state() s.crisis.guards={{by=2,of=4,team=1,ends=T+20,held={{x=101,y=46}}},{by=3,of=4,team=1,ends=T+20,held={{x=101,y=46}}}} PROP.RWAR_STATE=War.Pack(s) LOAD() look() assert(text():find("France and Britain protect Poland against",1,true) or text():find("Britain and France protect Poland against",1,true),text()) assert(text():find("They join at once",1,true)) GameInfo.DiplomaticStates[1].StateType="DIPLO_STATE_ALLIED" FRIENDS[k(0,2)]=true s=state() hot(heat(s)+1,0,s) PROP.RWAR_STATE=War.Pack(s) LOAD() look() assert(text():find("It joins at once",1,true),text()) assert(text():find("Britain protects Poland",1,true) and not text():find("France protect",1,true) and not text():find("France and Britain protect",1,true),text()) FRIENDS={} HUM[3]=true s=state() hot(heat(s)+1,0,s) PROP.RWAR_STATE=War.Pack(s) LOAD() look() assert(text():find("promised to protect Poland",1,true) and text():find("A player decides alone whether to join.",1,true),text())',
 'an error in the list at the top leaves the request for peace and the count': PARTS_ON + 'go(1) act(4,0) go(12) local s=state() s.wars[1].asks={{by=4,turn=T}} PROP.RWAR_STATE=War.Pack(s) LOAD() look() local n=0 for _ in text():gmatch("Poland asks for a peace conference") do n=n+1 end eq(n,1) local real=View.Answers View.Answers=function() error("test") end s=state() hot(heat(s)+2,0,s) PROP.RWAR_STATE=War.Pack(s) LOAD() UI_NOW=true UPDATE(1) UI_NOW=nil assert(Controls.OpenButton.text:find("War (",1,true),Controls.OpenButton.text) View.Answers=real LOG={} assert(press("Accept","Poland asks"),text()) assert(state().wars[1].agreed)',
 'an error in a new part leaves the war goals and the peace on the screen': PARTS_ON + 'go(1) declare(0,4) go(1) local f=View.CrisisRows View.CrisisRows=function() error("test") end UI_NOW=true UPDATE(1) UI_NOW=nil View.CrisisRows=f LOG={} assert(text():find("Choose your war goals",1,true),text()) assert(text():find("can\'t be shown",1,true))',
 'a friend can not be asked for a city, and the screen knows it': PARTS_ON + 'FRIENDS[k(0,4)]=true FRIENDS[k(4,0)]=true go(18) look() assert(text():find("No demand now: your side and Poland are friends or allies",1,true),text())',
 'no buttons for a request once talks are agreed': PARTS_ON + 'go(1) act(4,0) go(16) local s=state() local w=s.wars[1] w.agreed={} w.conference=nil w.asks={{by=4,turn=T}} PROP.RWAR_STATE=War.Pack(s) LOAD() look() assert(not text():find("Poland asks for",1,true),text())',
 'every kind of news has a sentence': PARTS_ON + 'go(1) for code in pairs(View.NEWS) do for me=0,2 do ME=me local s=state() s.news={{turn=T,result=code,by=0,from=2,of=4,x=101,y=46,key="HISTORIC",gold=150},{turn=T,result=code,by=2,from=0,of=4,x=1,y=1,key="BACK",gold=150}} PROP.RWAR_STATE=War.Pack(s) shown=nil look() end end',
}
def run(*parts):
    s = L.luaL_newstate(); L.luaL_openlibs(s)
    r = L.luaL_loadstring(s, '\n'.join(parts).encode()) or L.lua_pcall(s, 0, 1, 0)
    out = (L.lua_tolstring(s, -1, None) or b'').decode(); L.lua_close(s); return r, out
def many(jobs):      # each job has its own Lua, so they can run side by side
    with ThreadPoolExecutor(4) as pool: return list(pool.map(lambda j: run(*j), jobs))
bad = 0
def show(name, wrong, text=''):
    global bad; bad += bool(wrong); print('FAIL ' if wrong else 'ok   ', name, text)
for name, code in rule_tests.items(): r, out = run(rules, WORLD, code); show(name, r, out if r else '')
tot = []
worlds = many([(rules, WORLD, 'SEED=%d' % seed, FUZZ, 'return SUM') for seed in range(1, 301)])
twice = many([(rules, WORLD, 'SEED=%d' % (i // 2 + 1), FUZZ, 'return SUM..table.concat(TRACE)') for i in range(80)])
show('the same war twice gives the same result', any(twice[i] != twice[i + 1] or twice[i][0] for i in range(0, 80, 2)))
for seed, (r, out) in enumerate(worlds, 1):
    if r: show('made-up wars, number %d' % seed, r, out); break
    tot.append([int(x) for x in out.split(',')])
else: show('300 made-up worlds: %d conferences, %d countries joined, longest war %d turns' % (sum(t[0] for t in tot), sum(t[1] for t in tot), max(t[2] for t in tot)), sum(t[0] for t in tot) == 0)
load = 'function LOAD() GameEvents=nil ' + GAME.split('GameEvents=ev()')[0].split('PROP=PROP or {}')[1] + ' GameEvents=ev() ' + engine + '\n' + main + '\nend LOAD()'
for name, code in {**game_tests, **part_tests}.items(): r, out = run(rules, WORLD, GAME, load, code); show(name, r, out if r else '')
tree = ET.fromstring(read('UI', 'ReliveWarPanel.xml')); parts = {i.get('Name'): [e.get('ID') for e in i.iter() if e.get('ID')] for i in tree.iter('Instance')}
PARTS = 'PARTS={' + ','.join('%s={%s}' % (n, ','.join('"%s"' % x for x in v)) for n, v in parts.items()) + '}'
screen = 'do ' + view.replace('View = {}', 'View = {} ', 1) + '\nend do ' + parts_view + '\nend do ' + panel + '\nend'
for name, code in {**screen_tests, **part_screens}.items(): r, out = run(rules, WORLD, GAME, load, PARTS, SCREEN, screen, code); show('screen: ' + name, r, out if r else '')
if len(sys.argv) > 2:      # what the screen says, for a preview picture
    for n, code in (('goals', screen_tests['voting, taking back and giving back by clicking'] + ' return GOALS'), ('votes', screen_tests['voting, taking back and giving back by clicking'] + ' return VOTES')): open(os.path.join(sys.argv[2], n + '.txt'), 'w', encoding='utf-8').write(run(rules, WORLD, GAME, load, PARTS, SCREEN, screen, code)[1])
show('every control the screen uses exists', not set(re.findall(r'Controls\.(\w+)', panel)) <= {e.get('ID') for e in tree.iter()})
mod = ET.fromstring(read('ReliveWar.modinfo')); listed = {f.text for f in mod.find('Files')}; used = {f.text for part in ('FrontEndActions', 'InGameActions') for a in mod.find(part) for f in a.findall('File')}
disk = {os.path.relpath(os.path.join(d, f), ROOT).replace(os.sep, '/') for d, _, fs in os.walk(ROOT) for f in fs} - {'ReliveWar.modinfo'}
used |= {f[:-4] + '.lua' for f in used if f.endswith('.xml')}      # a window brings its own script
show('the modinfo lists exactly the files that exist', listed != disk or used != listed)
# "No loyalty" in the game's database: a small copy of its tables, with the game's own numbers
db = sqlite3.connect(':memory:'); db.executescript('''PRAGMA foreign_keys=ON;
CREATE TABLE GlobalParameters (Name TEXT PRIMARY KEY, Value TEXT NOT NULL); INSERT INTO GlobalParameters VALUES ('LOYALTY_PER_TURN_FROM_NEARBY_CITIZEN_PRESSURE_MAX_LOYALTY','20'), ('LOYALTY_MAXIMUM','100');
CREATE TABLE DynamicModifiers (ModifierType TEXT PRIMARY KEY); INSERT INTO DynamicModifiers VALUES ('MODIFIER_PLAYER_CITIES_ADJUST_IDENTITY_PER_TURN');
CREATE TABLE Modifiers (ModifierId TEXT PRIMARY KEY, ModifierType TEXT NOT NULL REFERENCES DynamicModifiers, SubjectRequirementSetId TEXT);
CREATE TABLE ModifierArguments (ModifierId TEXT NOT NULL REFERENCES Modifiers, Name TEXT NOT NULL, Value TEXT NOT NULL, PRIMARY KEY (ModifierId, Name));
CREATE TABLE Traits (TraitType TEXT PRIMARY KEY); INSERT INTO Traits VALUES ('TRAIT_LEADER_MAJOR_CIV');
CREATE TABLE TraitModifiers (TraitType TEXT NOT NULL REFERENCES Traits, ModifierId TEXT NOT NULL REFERENCES Modifiers, PRIMARY KEY (TraitType, ModifierId));''')
db.executescript(read('Data', 'NoLoyalty.sql')); q = lambda s: db.execute(s).fetchall()
show('no loyalty: no pressure between cities, and nothing else in the settings changes', dict(q('SELECT * FROM GlobalParameters')) != {'LOYALTY_PER_TURN_FROM_NEARBY_CITIZEN_PRESSURE_MAX_LOYALTY': '0', 'LOYALTY_MAXIMUM': '100'})
LOSS = 10 + 4 + 3 + 5 + 2 + 2      # a turn: occupation, hunger, religion, World Congress, two government cards
gain = q("SELECT a.Value FROM TraitModifiers t JOIN Modifiers m USING (ModifierId) JOIN ModifierArguments a USING (ModifierId) WHERE t.TraitType='TRAIT_LEADER_MAJOR_CIV' AND a.Name='Amount' AND m.SubjectRequirementSetId IS NULL")
show('no loyalty: every country gains more each turn than all losses together', len(gain) != 1 or int(gain[0][0]) <= LOSS)
acts = [a for a in mod.find('InGameActions') if any(f.text == 'Data/NoLoyalty.sql' for f in a.findall('File'))]; crit = {c.get('id'): c for c in mod.find('ActionCriteria')}
rule = crit.get(acts[0].get('criteria')) if len(acts) == 1 else None; one = rule.find('ConfigurationValueMatches') if rule is not None else None
show('no loyalty: the game only loads it with the checkbox on', one is None or [one.findtext(x) for x in ('Group', 'ConfigurationId', 'Value')] != ['Game', 'RWAR_NOLOYALTY', '1'] or "'Game', 'RWAR_NOLOYALTY'" not in read('Config', 'Config.sql'))
print('PROBLEMS' if bad else 'ALL CHECKS PASSED'); sys.exit(bool(bad))
