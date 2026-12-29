"""python -I war/tools/check_crisis.py <64-bit lua51.dll>: checks crises and revenge (ReliveWarCrisis.lua) in the pretend world."""
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pretend

# Germany and Italy are one human team. Krakow 101:46 (Poland) is Germany's historic claim, Trieste 92:37 (Austria) Italy's, Munich 89:45 (Germany) France's, Alexandria 117:6 (Britain) the Ottomans'.
START = r'''
only("crisis","revenge")
N=War.CRISIS HOT=0
function calm() for p=0,LAST do POWER[p]=100 end end
function why(p,x,y) local ok,r=War.CanDemand(S,world,p,x,y) return ok or r end
function cwhy(p,x,y) local ok,r=War.CanBuildClaim(S,world,p,x,y) return ok or r end
function open(t) turn(t-T) end                -- until this turn
function one() return War.Crises(S)[1] end
function count(act,f) local n=0 for _,a in ipairs(ACTS) do local ok=a.act==act for k,v in pairs(f or {}) do ok=ok and a[k]==v end if ok then n=n+1 end end return n end
function truce(a,b) return War.TruceEnd(S,world,a,TEAM[b]) end
function war(a,b) return War.Between(S,world,a,b) end
function peace(a,b,wins) -- the war ends now; wins: cities the holder won. Straight to the conference, so that tests stay short
 local w=war(a,b) for i=1,2 do for _,p in ipairs(War.Members(world,w.teams[i])) do w.points[p]=0 end end
 w.agreed={} w.start=math.min(w.start,T-20) turn() w=war(a,b) assert(w and w.conference,"no conference")
 for _,d in ipairs(w.conference.demands) do d.votes={{},{}} d.against=0 if wins and wins[d.key] then d.votes[d.side]={d.by} end end turn() eq(war(a,b),nil,"the war after the peace") end
function strong(p,n) POWER[p]=n S.power[p]=n end
function quiet() for p=0,LAST do if not HUM[p] then GOLD[p]=0 end end end
function krakow() quiet() open(16) strong(GER,300) assert(cmd(GER,{Do="DEMAND",X=101,Y=46})) end       -- 400 against 100: Poland gives in
quiet()
'''
T = {
 'historic claims, and none while the own side has the city': 'local c=War.Claims(S,world,GER) eq(#c,1) eq(c[1].x..":"..c[1].y,"101:46") eq(c[1].owner,POL) eq(c[1].kind,"HISTORIC") eq(c[1].ends,nil) eq(#War.Claims(S,world,RUS),1) eq(War.Claims(S,world,ITA)[1].owner,AUS) eq(War.Claims(S,world,FRA)[1].owner,GER) eq(War.Claims(S,world,AUS)[1].owner,ITA) eq(War.Claims(S,world,OTT)[1].owner,BRI) eq(#War.Claims(S,world,SPA),0) at(101,46).p=ITA eq(#War.Claims(S,world,GER),0) eq(War.HasClaim(S,world,TEAM[GER],101,46),false) eq(#War.Claims(S,world,RUS),1)',
 'the other names of France and Russia': 'NAMES[SPA]="RWW_USSR" NAMES[NOR]="RWW_FREE_FRANCE" eq(War.Claims(S,world,SPA)[1].owner,POL) eq(War.Claims(S,world,NOR)[1].owner,GER)',
 'a claimed city is worth 35, a capital stays 40': 'eq(War.Worth(S,world,GER,POL,101,46),35) eq(War.Worth(S,world,ITA,POL,101,46),35) eq(War.Worth(S,world,SPA,POL,101,46),25) eq(War.Worth(S,world,GER,POL,104,50),40) at(104,50).cap=false at(101,46).cap=true turn() eq(War.Worth(S,world,GER,POL,101,46),40)',
 'a computer picks its claimed city as a goal': 'begin(RUS,POL) local g=war(RUS,POL).goals[1] eq(g.x..":"..g.y,"101:46") eq(g.worth,35)',
 'a demand, giving in, and what follows': 'krakow() eq(heat(),4,"tension") eq(one().state,"YIELDED") eq(at(101,46).p,POL) eq(find("CEDE"),nil) turn() eq(at(101,46).p,GER) eq(#War.Crises(S),0) eq(heat(),4-1+16,"tension") eq(truce(GER,POL),T+10) eq(War.GotCity(S,GER,T),true) eq(War.GotCity(S,GER,T+1),false) eq(War.GotCity(S,ITA,0),false) assert(say("CRISIS_ASKED") and say("CRISIS_YIELDED") and say("CRISIS_CEDED")) eq(S.loyal["101:46"].from,POL) local r=War.Claims(S,world,POL) eq(#r,1) eq(r[1].kind,"REVENGE") eq(r[1].ends,T+50)',
 'why a demand is not possible': r'''quiet() eq(why(GER,101,46),"EARLY") open(15) eq(why(GER,101,46),"EARLY") open(16) eq(why(GER,101,46),true) eq(why(ITA,101,46),true,"the teammate")
 eq(why(GER,72,61),"NOCLAIM") eq(why(GER,1,1),"GONE") eq(why(GER,"101",46),"GONE") eq(why(GER,101.5,46),"GONE") eq(why(GER),"GONE") eq(why(GER,88,57),"OWN") eq(why(99,101,46),"GONE")
 UNMET[GER..":"..POL]=true eq(why(GER,101,46),"UNMET") UNMET={} FRIEND[ITA..":"..POL]=true eq(why(GER,101,46),"FRIEND") FRIEND={} ALLY[GER..":"..POL]=true eq(why(GER,101,46),"FRIEND") ALLY={}
 S.truce["20:24"]=T+1 eq(why(GER,101,46),"TRUCE") S.truce={} S.crisis.lost[POL]=T-19 eq(why(GER,101,46),"LOST") S.crisis.lost[POL]=T-20 eq(why(GER,101,46),true) S.crisis.asked[20]=T-19 eq(why(ITA,101,46),"AGAIN") S.crisis.asked[20]=T-20 eq(why(ITA,101,46),true)
 at(104,50).cap=false at(101,46).cap=true eq(why(GER,101,46),"CAPITAL") at(104,50).cap=true at(101,46).cap=false at(104,50).p=RUS at(101,46).cap=nil eq(why(GER,101,46),"CAPITAL","the only city") at(104,50).p=POL
 world.Capital=function() end at(104,50).p=RUS eq(why(GER,101,46),"LAST") at(104,50).p=POL DEAD[POL]=true eq(why(GER,101,46),"GONE") DEAD={} S.on=nil eq(why(GER,101,46),"OFF")''',
 'no demand while either side is at war': 'quiet() open(16) local w=begin(FRA,ITA) eq(why(GER,101,46),"WAR") S.wars={} begin(RUS,POL) eq(why(GER,101,46),"OWNERWAR") S.wars={} begin(GER,POL) eq(why(GER,101,46),"WAR")',
 'a revenge claim can be pressed while the holder fights somebody else': 'quiet() open(16) S.origin["101:46"]=GER S.revenge.claims["101:46"]={by=GER,x=101,y=46,ends=T+50} begin(RUS,POL) eq(why(GER,101,46),true) eq(why(ITA,101,46),true) begin(GER,POL) eq(why(GER,101,46),"WAR")',
 'at most two crises, and one of a computer country': 'quiet() open(16) HUM[BRI]=true HUM[FRA]=true eq(why(OTT,117,6),true) S.crisis.list={{id=90,by=RUS,owner=POL,x=101,y=46,turn=T,since=T,state="ASKED",computer=true}} S.crisis.nextId=91 eq(why(OTT,117,6),"FULL") eq(why(FRA,89,45),true) eq(why(GER,101,46),"RUNNING") assert(cmd(FRA,{Do="DEMAND",X=89,Y=45})) eq(#War.Crises(S),2) S.crisis.asked={} eq(why(ITA,92,37),"FULL")',
 'the owner refuses below 1.5 times and gives in from 2.5': r'''quiet() open(16) for _,t in ipairs({{49,"REFUSE"},{50,"EITHER"},{149,"EITHER"},{150,"GIVE"}}) do strong(GER,t[1]) eq(War.CrisisMood(S,world,GER,101,46),t[2],t[1]) end
 HUM[POL]=true eq(War.CrisisMood(S,world,GER,101,46),"EITHER") HUM[POL]=nil eq(War.CrisisMood(S,world,GER,88,57),nil) strong(POL,0) eq(War.CrisisMood(S,world,GER,101,46),"GIVE") strong(GER,0) strong(ITA,0) eq(War.CrisisMood(S,world,GER,101,46),"REFUSE")''',
 'the answer follows the limits, with a hidden point in between': r'''quiet() open(16) local text=War.Pack(S) local points={}
 for _,o in ipairs({POL,RUS,AUS,BRI,SPA,NOR}) do at(101,46).p=o local first,was for n=140,260 do S=War.Unpack(text) for p=0,LAST do S.power[p]=0 end S.power[GER]=n S.power[o]=100 if why(GER,101,46)~=true then break end assert(cmd(GER,{Do="DEMAND",X=101,Y=46})) local yes=one().state=="YIELDED" if n<150 then eq(yes,false) end if n>=250 then eq(yes,true) end assert(not (was and not yes),"stronger but refused") if yes and not first then first=n end was=yes end points[#points+1]=first end
 assert(#points>=5) local d={} for _,v in ipairs(points) do assert(v>150 and v<250,v) d[v]=true end local n=0 for _ in pairs(d) do n=n+1 end assert(n>=4,"nearly all the same")''',
 'a refusal, then backing down': 'quiet() open(16) assert(cmd(GER,{Do="DEMAND",X=101,Y=46})==true) strong(GER,10) S.crisis.list={} S.crisis.asked={} assert(cmd(GER,{Do="DEMAND",X=101,Y=46})) local id=one().id eq(one().state,"REFUSED") eq(one().ends,T+3) eq(cmd(POL,{Do="BACKDOWN",Id=id}),false) eq(cmd(FRA,{Do="FIGHT",Id=id}),false) eq(cmd(GER,{Do="YIELD",Id=id}),false) assert(cmd(ITA,{Do="BACKDOWN",Id=id})) eq(cmd(GER,{Do="BACKDOWN",Id=id}),false,"a second click") eq(cmd(GER,{Do="FIGHT",Id=id}),false) S.crisis.asked={} eq(why(ITA,101,46),"OFFLIMITS") quiet() turn(29) eq(why(GER,101,46),"OFFLIMITS") turn() eq(why(GER,101,46),true)',
 'backing down gives the owner 10 points in the next war, for 30 turns': r'''quiet() open(16) strong(GER,10) assert(cmd(GER,{Do="DEMAND",X=101,Y=46})) cmd(GER,{Do="BACKDOWN",Id=one().id}) local text,t=War.Pack(S),T begin(FRA,POL) eq(war(FRA,POL).points[POL],nil) local w=begin(POL,ITA) eq(w.points[POL],10) S.wars={} eq(begin(GER,POL).points[POL],nil,"only once")
 S=War.Unpack(text) T=t+29 eq(begin(GER,POL).points[POL],10) S=War.Unpack(text) T=t+30 eq(begin(GER,POL).points[POL],nil) S=War.Unpack(text) T=t turn(31) eq(next(S.crisis.favour),nil) eq(next(S.crisis.off),nil)''',
 'waiting too long counts as backing down': 'quiet() open(16) strong(GER,10) POWER[GER]=10 cmd(GER,{Do="DEMAND",X=101,Y=46}) turn(2) eq(#War.Crises(S),1) turn() eq(#War.Crises(S),0) assert(say("CRISIS_BACKED")) assert(S.crisis.off["20/101:46"] and S.crisis.favour[POL.."/20"])',
 'war after a refusal, declared by the teammate': 'quiet() open(16) strong(GER,10) cmd(GER,{Do="DEMAND",X=101,Y=46}) local h=heat() assert(cmd(ITA,{Do="FIGHT",Id=one().id})) eq(heat(),h+20) eq(S.score[ITA],20) eq(#War.Crises(S),0) local w=war(GER,POL) eq(w.who[1],ITA) eq(w.joined,false) assert(say("CRISIS_WAR")) eq(next(S.crisis.off),nil) eq(#S.wars,1)',
 'the game refuses the war: tried again, and nothing counts as done': 'quiet() open(16) POWER[GER]=10 strong(GER,10) cmd(GER,{Do="DEMAND",X=101,Y=46}) REFUSE=true local id=one().id assert(cmd(GER,{Do="FIGHT",Id=id})) eq(cmd(GER,{Do="FIGHT",Id=id}),false) eq(one().state,"WAR") eq(say("CRISIS_WAR"),nil) turn(4) eq(#S.wars,0) eq(count("ATTACK"),5) REFUSE=false turn() eq(#S.wars,1) eq(#War.Crises(S),0) turn(3) eq(count("ATTACK"),6)',
 'a war the game never allows ends the crisis, or the player backs down': 'quiet() open(16) POWER[GER]=10 strong(GER,10) cmd(GER,{Do="DEMAND",X=101,Y=46}) REFUSE=true cmd(GER,{Do="FIGHT",Id=one().id}) local text,t=War.Pack(S),T turn(10) eq(#War.Crises(S),0) assert(say("CRISIS_OVER")) eq(next(S.crisis.off),nil) S=War.Unpack(text) T=t assert(cmd(ITA,{Do="BACKDOWN",Id=one().id})) eq(#War.Crises(S),0)',
 'the game refuses the handover: tried again': 'krakow() NOGIFT=true local h=heat() turn(3) eq(at(101,46).p,POL) eq(count("CEDE"),3) eq(truce(GER,POL),0) eq(#S.crisis.got,0) eq(#War.Claims(S,world,POL),0) eq(S.crisis.lost[POL],nil) NOGIFT=false turn() eq(at(101,46).p,GER) eq(#S.crisis.got,1) turn(3) eq(count("CEDE"),4)',
 'a handover the game never allows does not block other crises': 'krakow() NOGIFT=true turn(10) eq(#War.Crises(S),0) assert(say("CRISIS_OVER")) eq(#S.crisis.got,0)',
 'a human owner answers, either teammate': 'quiet() open(16) HUM[FRA]=true strong(FRA,900) assert(cmd(FRA,{Do="DEMAND",X=89,Y=45})) local id=one().id eq(one().state,"ASKED") eq(one().ends,T+3) eq(cmd(FRA,{Do="YIELD",Id=id}),false) eq(cmd(POL,{Do="REFUSE",Id=id}),false) eq(cmd(FRA,{Do="FIGHT",Id=id}),false,"before the answer") eq(cmd(GER,{Do="YIELD"}),false) eq(cmd(GER,{Do="YIELD",Id="1"}),false) assert(cmd(ITA,{Do="YIELD",Id=id})) eq(cmd(GER,{Do="REFUSE",Id=id}),false,"the other one was first") turn() eq(at(89,45).p,FRA)',
 'a human owner who does not answer refuses': 'quiet() open(16) HUM[FRA]=true strong(FRA,900) cmd(FRA,{Do="DEMAND",X=89,Y=45}) turn(2) eq(one().state,"ASKED") turn() eq(one().state,"REFUSED") eq(one().ends,T+3) turn(2) eq(#War.Crises(S),1) turn() eq(#War.Crises(S),0)',
 'an owner whose player left the game is judged like a computer': 'quiet() open(16) HUM[FRA]=true POWER[FRA]=900 cmd(FRA,{Do="DEMAND",X=89,Y=45}) HUM[GER]=nil HUM[ITA]=nil turn() eq(one().state,"YIELDED")',
 'a second click on a demand does nothing': 'krakow() local h=heat() eq(cmd(GER,{Do="DEMAND",X=101,Y=46}),false) eq(cmd(ITA,{Do="DEMAND",X=101,Y=46}),false) eq(heat(),h) eq(#War.Crises(S),1)',
 'the crisis ends if the city changes hands': 'krakow() at(101,46).p=RUS eq(cmd(GER,{Do="BACKDOWN",Id=one().id}),false) turn() eq(#War.Crises(S),0) eq(at(101,46).p,RUS) eq(find("CEDE"),nil) assert(say("CRISIS_OVER"))',
 'a city captured by somebody else ends it at once': 'krakow() begin(RUS,POL) take(RUS,101,46) eq(#War.Crises(S),0)',
 'a conference that gives the city away comes before the handover': 'quiet() open(16) begin(RUS,POL) take(RUS,101,46) S.origin["101:46"]=GER S.revenge.claims["101:46"]={by=GER,x=101,y=46,ends=T+50} strong(GER,900) POWER[GER]=900 local w=war(RUS,POL) w.agreed={} w.start=T-20 turn() assert(w.conference or war(RUS,POL).conference) assert(cmd(GER,{Do="DEMAND",X=101,Y=46})) eq(one().state,"YIELDED") w=war(RUS,POL) w.conference.demands[1].votes={{},{}} turn() eq(at(101,46).p,POL) eq(find("CEDE"),nil) turn() eq(#War.Crises(S),0) eq(at(101,46).p,POL)',
 'the crisis ends if one of the two is gone': 'krakow() DEAD[POL]=true turn() eq(#War.Crises(S),0) eq(find("CEDE"),nil)',
 'the crisis ends if the two sides fight for another reason': 'krakow() begin(POL,ITA) eq(#War.Crises(S),0) assert(say("CRISIS_OVER")) turn() eq(find("CEDE"),nil)',
 'declaring war with the button of the game counts as the answer to a refusal': 'quiet() open(16) strong(GER,10) cmd(GER,{Do="DEMAND",X=101,Y=46}) begin(ITA,POL) eq(#War.Crises(S),0) assert(say("CRISIS_WAR"))',
 'building a claim': r'''local x,y=95,42 eq(cwhy(GER,x,y),"CAPITAL") x,y=100,40 eq(cwhy(SPA,x,y),"FAR") GOLD[ITA]=199 at(86,40).x=96 at(96,40).y=41 eq(cwhy(ITA,x,y),"GOLD") GOLD[ITA]=450 eq(cwhy(ITA,x,y),true) assert(cmd(ITA,{Do="CLAIM",X=x,Y=y})) eq(GOLD[ITA],250) eq(cmd(ITA,{Do="CLAIM",X=x,Y=y}),false) eq(GOLD[ITA],250,"gold after a second click") eq(cwhy(ITA,x,y),"BUILDING") eq(War.ClaimBuilding(S,world,ITA).ready,T+10)
 local start=T turn(9) eq(War.HasClaim(S,world,TEAM[ITA],x,y),false) turn() local ok,kind=War.HasClaim(S,world,TEAM[GER],x,y) eq(ok,true) eq(kind,"BUILT") assert(say("CLAIM_READY")) eq(cwhy(ITA,x,y),"HAVE") eq(cwhy(ITA,88,57),"OWN") eq(War.ClaimBuilding(S,world,ITA),nil) eq(#War.Claims(S,world,ITA),2) turn(29) eq(War.HasClaim(S,world,TEAM[ITA],x,y),true) turn() eq(War.HasClaim(S,world,TEAM[ITA],x,y),false) eq(#S.crisis.claims,0)''',
 'a built claim can be demanded': 'S.crisis.claims={{by=GER,x=100,y=40,ready=5,ends=60}} quiet() open(16) strong(GER,900) assert(cmd(ITA,{Do="DEMAND",X=100,Y=40})) turn() eq(at(100,40).p,ITA,"whoever demands gets it")',
 'Britain and France protect after a crisis': r'''krakow() turn() local g=War.Protected(S,world) eq(#g,2) eq(g[1].of,AUS) eq(g[1].team,TEAM[GER]) eq(g[1].ends,T+30) eq(g[1].by,FRA) eq(g[2].by,BRI) assert(say("PROTECTS")) eq(War.CrisisMood(S,world,GER,92,37),"REFUSE","400 against 300")
 begin(GER,AUS) turn() assert(war(FRA,GER) and war(BRI,GER)) eq(count("JOIN",{by=FRA}),1) eq(war(FRA,GER).promise,true) eq(find("JOIN",{by=FRA}).promise,true) turn(3) eq(count("JOIN"),2)''',
 'protection only against that side, only for claimed cities, and not after 30 turns': 'krakow() turn() begin(GER,SPA) turn() eq(find("JOIN"),nil) S.wars={} begin(RUS,AUS) turn() eq(find("JOIN"),nil) S.wars={} hot(0) turn(29) eq(#War.Protected(S,world),0) begin(GER,AUS) turn() eq(find("JOIN"),nil)',
 'protection for a listed country keeps the usual joining': 'krakow() turn() S.crisis.guards[1].of=POL S.crisis.guards[1].held={{x=104,y=50}} begin(GER,POL) turn() eq(war(FRA,GER).joined,true) eq(War.Foe(S,world),TEAM[GER])',
 'a protector is tried again, also after the protection has run out': 'krakow() turn() turn(29) eq(#War.Protected(S,world),2) begin(GER,AUS) REFUSE=true turn(4) eq(count("JOIN",{by=BRI}),4) eq(#War.Protected(S,world),0) REFUSE=false turn() assert(war(BRI,GER)) turn(2) eq(count("JOIN",{by=BRI}),5)',
 'a claim that comes after the crisis is protected too, for the same 30 turns': 'krakow() turn() S.revenge.claims["89:45"]={by=GER,x=89,y=45,ends=T+99} at(89,45).p=SPA turn(2) local g for _,v in ipairs(War.Protected(S,world)) do if v.of==SPA then g=v end end assert(g,"nobody protects Spain") for _,v in ipairs(War.Protected(S,world)) do eq(v.ends,g.ends) end turn(30) eq(#War.Protected(S,world),0)',
 'handing the city to a teammate does not end the crisis': 'quiet() open(16) HUM[FRA]=true strong(FRA,900) assert(cmd(FRA,{Do="DEMAND",X=89,Y=45})) at(89,45).p=ITA turn() eq(one().owner,ITA) assert(cmd(GER,{Do="YIELD",Id=one().id})) at(89,45).p=GER turn() eq(at(89,45).p,FRA)',
 'attacking in spite of the truce after a crisis costs tension and points, once': 'krakow() turn() local h=heat() local w=begin(GER,POL) assert(say("TRUCE_BROKEN")) eq(say("TRUCE_BROKEN").by,GER) assert(heat()>=h+16) assert((w.points[POL] or 0)>=10) S.wars={} turn() begin(GER,POL) local n=0 for _,v in ipairs(S.news) do if v.result=="TRUCE_BROKEN" then n=n+1 end end eq(n,1)',
 'a city that became the last one is not handed over': 'krakow() at(104,50).p=RUS turn() eq(at(101,46).p,POL) eq(#War.Crises(S),0) assert(say("CRISIS_OVER"))',
 'a city that a conference votes on is handed over after it, or not at all': 'quiet() open(16) HUM[RUS]=true HUM[POL]=true begin(RUS,POL) take(RUS,101,46) S.origin["101:46"]=GER S.revenge.claims["101:46"]={by=GER,x=101,y=46,ends=T+50} assert(cmd(GER,{Do="DEMAND",X=101,Y=46})) local w=war(RUS,POL) w.agreed={} w.start=T-20 assert(cmd(RUS,{Do="YIELD",Id=one().id})) turn() assert(war(RUS,POL).conference,"no conference") eq(find("CEDE"),nil) eq(at(101,46).p,RUS) turn(3) eq(at(101,46).p,GER) eq(one(),nil)',
 'a country never loses its last city through a conference and a crisis in the same turn': 'quiet() open(16) HUM[RUS]=true HUM[POL]=true begin(RUS,POL) at(123,58).p=NOR at(117,40).p=NOR take(RUS,101,46) S.origin["110:67"]=GER S.revenge.claims["110:67"]={by=GER,x=110,y=67,ends=T+50} at(110,67).cap=false at(101,46).cap=true assert(cmd(GER,{Do="DEMAND",X=110,Y=67})) local w=war(RUS,POL) w.agreed={} w.start=T-20 turn() w=war(RUS,POL) assert(w.conference) for _,d in ipairs(w.conference.demands) do d.keep=false end assert(cmd(RUS,{Do="YIELD",Id=one().id})) turn() eq(at(101,46).p,POL) turn(3) eq(#world.Cities(RUS),1) eq(at(110,67).p,RUS) eq(one(),nil)',
 'protectors stay out: allied or human; a truce only delays one': 'krakow() turn() ALLY[FRA..":"..ITA]=true S.truce["20:23"]=T+3 begin(GER,AUS) turn(2) eq(find("JOIN"),nil) turn(3) eq(count("JOIN",{by=FRA}),0) assert(war(BRI,GER)) S.wars={} ALLY={} turn() HUM[FRA]=true begin(GER,AUS) assert(say("PROTECT_CALL")) eq(say("PROTECT_CALL").by,FRA) eq(say("PROTECT_CALL").of,AUS) turn() eq(find("JOIN",{by=FRA}),nil) assert(war(BRI,GER))',
 'if one protector is the owner, the other one protects it': 'krakow() S.crisis.claims={{by=GER,x=72,y=61,ready=1,ends=99}} turn() local n=0 for _,g in ipairs(War.Protected(S,world)) do if g.of==BRI then n=n+1 eq(g.by,FRA) end end eq(n,1)',
 'the map option without joining switches protection and revenge joining off': 'S.joining=false krakow() turn() eq(#War.Protected(S,world),0) eq(War.RevengeAt(S,world,POL,TEAM[GER]),nil) begin(GER,AUS) hot(200) turn(5) eq(find("JOIN"),nil)',
 'nobody protects after a crisis of another country': 'quiet() open(16) HUM[RUS]=true strong(RUS,900) assert(cmd(RUS,{Do="DEMAND",X=101,Y=46})) turn() eq(at(101,46).p,RUS) eq(#War.Protected(S,world),0)',
 'a protected country that keeps its city is noted: after a war': 'krakow() turn() begin(GER,AUS) turn(2) assert(war(FRA,GER)) eq(#S.crisis.saved,0) peace(GER,AUS) eq(#S.crisis.saved,0) turn() eq(War.KeptSafe(S,FRA,T),true) eq(War.KeptSafe(S,BRI,T),true) eq(S.crisis.saved[1].how,"WAR") eq(S.crisis.saved[1].of,AUS) eq(#S.crisis.saved,2) peace(FRA,GER) turn(40) eq(#S.crisis.saved,2)',
 'and not if the city was lost': 'krakow() turn() begin(GER,AUS) take(GER,92,37) turn(2) peace(GER,AUS,{["92:37"]=true}) turn(2) eq(at(92,37).p,GER) eq(#S.crisis.saved,0)',
 'a protected country that keeps its city is noted when the demand is dropped, not when time just runs out': 'krakow() turn() local text,t=War.Pack(S),T turn(30) eq(#S.crisis.saved,0) eq(#War.Protected(S,world),0) S=War.Unpack(text) T=t S.crisis.asked={} strong(GER,10) assert(cmd(ITA,{Do="DEMAND",X=92,Y=37})) eq(one().state,"REFUSED") cmd(ITA,{Do="BACKDOWN",Id=one().id}) eq(#S.crisis.saved,2) eq(S.crisis.saved[1].how,"BACKDOWN")',
 'a revenge claim after a peace: 50 turns, only for the first owner': 'begin(GER,POL) take(GER,101,46) turn(2) eq(#War.Claims(S,world,POL),0,"during the war") peace(GER,POL,{["101:46"]=true}) local t=S.revenge.claims["101:46"].ends-50 eq(t,T) eq(War.Claims(S,world,POL)[1].kind,"REVENGE") quiet() turn(49) eq(#War.Claims(S,world,POL),1) turn() eq(#War.Claims(S,world,POL),0)',
 'a kept city brings a claim, a city given back does not': 'begin(GER,POL) take(GER,101,46) peace(GER,POL) eq(#War.Claims(S,world,POL),1) begin(RUS,NOR) take(RUS,87,70) peace(RUS,NOR) eq(at(87,70).p,NOR) eq(#War.Claims(S,world,NOR),0)',
 'the claim stays with the first owner when others fight over the city': 'begin(GER,POL) take(GER,101,46) peace(GER,POL,{["101:46"]=true}) quiet() turn(5) begin(RUS,GER) take(RUS,101,46) peace(RUS,GER,{["101:46"]=true}) eq(S.revenge.claims["101:46"].by,POL) eq(S.revenge.claims["101:46"].ends,T+50) eq(War.Claims(S,world,POL)[1].owner,RUS) for _,c in ipairs(War.Claims(S,world,GER)) do eq(c.kind,"HISTORIC") end eq(War.RevengeAt(S,world,POL,TEAM[GER]),nil)',
 'the claim ends when the first owner has the city back for good': 'begin(GER,POL) take(GER,101,46) peace(GER,POL,{["101:46"]=true}) turn(11) local text,t=War.Pack(S),T begin(POL,GER) take(POL,101,46) turn() eq(#War.Claims(S,world,POL),0) assert(S.revenge.claims["101:46"]) peace(POL,GER,{["101:46"]=true}) turn() eq(S.revenge.claims["101:46"],nil) S=War.Unpack(text) T=t at(101,46).p=GER begin(POL,GER) take(POL,101,46) turn() peace(POL,GER) turn() eq(at(101,46).p,GER,"given back at the conference") eq(#War.Claims(S,world,POL),1)',
 'no revenge claim for a dead country': 'krakow() S.origin["101:46"]=SPA DEAD[SPA]=true turn() eq(next(S.revenge.claims),nil) S.origin["101:46"]=POL S.revenge.claims["101:46"]={by=POL,x=101,y=46,ends=T+50} DEAD[POL]=true turn() eq(next(S.revenge.claims),nil)',
 'at what tension revenge joins': 'for _,t in ipairs({{FRA,10},{BRI,10},{POL,20},{NOR,20},{RUS,30},{USA,40},{SPA,40}}) do S.revenge.claims={["101:46"]={by=t[1],x=101,y=46,ends=T+50}} at(101,46).p=GER eq(War.RevengeAt(S,world,t[1],TEAM[GER]),t[2]) eq(War.RevengeAt(S,world,t[1],TEAM[RUS]),nil) eq(War.RevengeAt(S,world,t[1]==FRA and BRI or FRA,TEAM[GER]),nil) end HUM[SPA]=true eq(War.RevengeAt(S,world,SPA,TEAM[GER]),nil)',
 'revenge joins a war against a country in no list, without the stages': 'at(101,46).p=GER S.revenge.claims["101:46"]={by=POL,x=101,y=46,ends=T+50} begin(GER,SPA) hot(36) turn() eq(find("JOIN"),nil,"at 19") hot(40) REFUSE=true turn() eq(find("JOIN",{by=POL}).by,POL) turn(2) eq(count("JOIN",{by=POL}),3) REFUSE=false turn() eq(war(POL,GER).joined,true) local n=count("JOIN",{by=POL}) turn(2) eq(count("JOIN",{by=POL}),n)',
 'revenge respects a truce, and does not join against a side that was attacked': 'at(101,46).p=GER S.revenge.claims["101:46"]={by=POL,x=101,y=46,ends=T+50} hot(100) begin(SPA,GER) turn(3) eq(find("JOIN",{by=POL}),nil) S.wars={} S.truce["20:24"]=T+4 begin(GER,SPA) turn(3) eq(find("JOIN",{by=POL}),nil) turn() assert(war(POL,GER))',
 'whoever joined for revenge and made peace stays out of that war': 'only("revenge") for _,p in ipairs({FRA,BRI,POL,NOR,RUS,USA}) do HUM[p]=true end at(101,46).p=GER S.revenge.claims["101:46"]={by=AUS,x=101,y=46,ends=T+90} hot(100) begin(GER,SPA) turn(2) assert(war(AUS,GER)) peace(AUS,GER) hot(100) turn(14) eq(war(AUS,GER),nil) peace(GER,SPA) hot(100) turn(12) begin(GER,SPA) hot(100) turn() assert(war(AUS,GER))',
 'revenge works against any main threat, and not against another attacker': 'at(101,46).p=RUS S.revenge.claims["101:46"]={by=AUS,x=101,y=46,ends=T+90} begin(RUS,NOR) hot(90,GER) S.score[RUS]=30 turn(2) eq(S.threat,GER) eq(find("JOIN",{by=AUS}),nil) hot(90,RUS) turn() eq(S.threat,RUS) assert(war(AUS,RUS)) eq(war(AUS,RUS).promise,true)',
 'a demand, a city got that way and a broken truce are charged to the country that did it': 'krakow() turn() eq(S.score[GER],19) eq(S.score[POL],nil) War.Begin(S,world,GER,POL,false,nil,nil,"UNSURE") eq(S.score[GER],19) eq(say("TRUCE_BROKEN").uncounted,true) S.wars={} S.crisis.truce["20:24"]=T+5 begin(ITA,POL) eq(S.score[ITA],20+16) eq(S.score[GER],19)',
 'revenge and the usual joining do not join twice': 'at(101,46).p=GER S.revenge.claims["101:46"]={by=FRA,x=101,y=46,ends=T+50} hot(60) begin(GER,POL) turn() eq(count("JOIN",{by=FRA}),1)',
 'a claim over a city that goes back this turn brings nobody in': 'at(101,46).p=GER S.revenge.claims["101:46"]={by=POL,x=101,y=46,ends=T+50} begin(GER,SPA) hot(100) S.threat=GER local acts={{act="GIVE",x=101,y=46,to=POL}} War.Fire("join",S,world,acts) eq(#acts,1) acts={} War.Fire("join",S,world,acts) eq(#acts,1)',
 'a computer demands from 1.3 times, and fights if that is still true': r'''quiet() HUM={} at(89,45).p=SPA TEAM[ITA]=50 POWER[RUS]=129 for t=1,40 do turn() eq(say("CRISIS_ASKED"),nil) end POWER[RUS]=130 for t=1,14 do turn() if one() then break end end eq(one().by,RUS) eq(one().state,"REFUSED") local text,t=War.Pack(S),T turn() assert(war(RUS,POL)) S=War.Unpack(text) T=t POWER[RUS]=120 turn() eq(war(RUS,POL),nil) assert(S.crisis.off[TEAM[RUS].."/101:46"])''',
 'a computer demands revenge from equal strength, also while the holder fights': 'quiet() S.revenge.claims["101:46"]={by=NOR,x=101,y=46,ends=T+99} open(14) begin(FIN,POL) for t=1,14 do turn() if say("CRISIS_ASKED") then break end end eq(say("CRISIS_ASKED").by,NOR)',
 'a tired computer demands nothing': 'quiet() POWER[RUS]=900 POWER[FRA]=0 POWER[OTT]=0 POWER[AUS]=0 for t=1,40 do S.fat[RUS]=60 turn() eq(say("CRISIS_ASKED"),nil) end S.fat[RUS]=0 turn(12) assert(say("CRISIS_ASKED"))',
 'computer demands are spread out': r'''quiet() HUM={} for p=0,LAST do POWER[p]=1 end for _,p in ipairs({RUS,OTT,FRA,AUS}) do POWER[p]=100 end local turns,by,n={},{},0 REFUSE=true at(89,45).p=SPA TEAM[ITA]=50
 for t=1,60 do turn() for _,m in ipairs(S.news or {}) do if m.result=="CRISIS_ASKED" and m.turn==T then n=n+1 eq(turns[T],nil,"two on one turn") turns[T]=true by[m.by]=true end end end assert(by[RUS] and by[OTT] and by[FRA] and by[AUS],"somebody never got a turn") assert(not turns[16] or n>3)''',
 'a rich computer builds claims now and then': 'quiet() HUM={} for p=0,LAST do POWER[p]=100 end POWER[SPA]=500 GOLD[SPA]=5000 at(78,36).x=69 turn(70) local n=count("CHARGE",{from=SPA}) assert(n>=1 and n<=2,n) eq(count("CHARGE"),n)',
 'only crises on': 'only("crisis") S.revenge=nil krakow() turn() eq(at(101,46).p,GER) eq(S.revenge,nil) eq(#War.Claims(S,world,POL),0) begin(RUS,POL) turn(3)',
 'only revenge on': 'only("revenge") S.crisis=nil turn(20) eq(#War.Claims(S,world,GER),0) eq(why(GER,101,46),"OFF") eq(cwhy(GER,101,46),"OFF") eq(cmd(GER,{Do="DEMAND",X=101,Y=46}),false) begin(GER,POL) take(GER,101,46) turn() peace(GER,POL,{["101:46"]=true}) eq(#War.Claims(S,world,POL),1) eq(War.Worth(S,world,POL,GER,101,46),35) eq(#War.Protected(S,world),0) eq(#War.Crises(S),0) eq(War.GotCity(S,GER,0),false) eq(S.crisis,nil)',
 'the functions for the screen change nothing': r'''local function look() local a=War.Pack(S) for p=0,LAST do War.Claims(S,world,p) War.ClaimBuilding(S,world,p) War.GotCity(S,p,0) War.KeptSafe(S,p,0) for t=20,31 do War.HasClaim(S,world,t,101,46) War.RevengeAt(S,world,p,t) end for _,c in ipairs(C) do War.CanDemand(S,world,p,c.x,c.y) War.CrisisMood(S,world,p,c.x,c.y) War.CanBuildClaim(S,world,p,c.x,c.y) end end War.Crises(S) War.Protected(S,world) eq(War.Pack(S),a) end
 look() krakow() look() turn() look() begin(GER,AUS) turn(2) look() S.on=nil look() S=War.New() look() S.on={crisis=true,revenge=true} look()''',
}

# ===== Made-up games: people click anything, wars start, cities fall, countries die, and the game sometimes refuses. Randomness only here.
FUZZ = START + r'''
local seed=SEED*7919+17 local function rnd(n) seed=(seed*16807)%2147483647 return math.floor(seed/8)%n end
for p=0,LAST do POWER[p]=rnd(400) GOLD[p]=rnd(1500) end
if rnd(3)==0 then TEAM[ITA]=50 end if rnd(4)==0 then TEAM[BRI]=TEAM[FRA] end for i=1,rnd(3) do HUM[rnd(12)]=true end if rnd(4)==0 then HUM={} end
if rnd(8)==0 then S.joining=false end
local mode=rnd(6) if mode==0 then only("crisis") elseif mode==1 then only("revenge") end S.crisis,S.revenge=nil,nil
local DOES={"DEMAND","YIELD","REFUSE","FIGHT","BACKDOWN","CLAIM"} local TRACE,asks,gives,wars,guards,joins={},0,0,0,0,0
local seenGot=0
local function sound()
 for i,w in ipairs(S.wars) do for j=i+1,#S.wars do local v=S.wars[j] assert(not (w.teams[1]==v.teams[1] and w.teams[2]==v.teams[2] or w.teams[1]==v.teams[2] and w.teams[2]==v.teams[1]),"two wars between the same sides") end end
 assert(War.On(S,"crisis") or not S.crisis,"state of a part that is off") assert(War.On(S,"revenge") or not S.revenge)
 local list=War.Crises(S) assert(#list<=2,"too many crises") local ai=0 for i,c in ipairs(list) do for j=i+1,#list do assert(c.x~=list[j].x or c.y~=list[j].y) end end
 for _,c in ipairs(S.crisis and S.crisis.list or {}) do if c.computer then ai=ai+1 end assert(T-c.since<11,"a crisis is stuck") assert(TEAM[c.by]~=TEAM[c.owner]) end assert(ai<=1,"two computer crises")
 for _,p in ipairs(world.Majors()) do local seen={} for _,c in ipairs(War.Claims(S,world,p)) do local k=c.x..":"..c.y assert(not seen[k]) seen[k]=true assert(TEAM[c.owner]~=TEAM[p] and not DEAD[c.owner] and world.CityOwner(c.x,c.y)==c.owner and (not c.ends or c.ends>T)) end assert(GOLD[p]>=0) end
 for _,g in ipairs(War.Protected(S,world)) do assert(S.joining and TEAM[g.by]~=g.team and TEAM[g.of]~=g.team and g.ends>T) end
end
local CEDES=War.Ceded War.Ceded=function(s,w,new,old,x,y) gives=gives+1 local had=0 for _,c in ipairs(s.crisis.list) do if c.x==x and c.y==y and c.by==new and c.owner==old and c.state=="YIELDED" then had=had+1 end end eq(had,1,"crises behind a handover") assert(not War.Between(s,w,new,old),"handover in a war") CEDES(s,w,new,old,x,y) assert(s.truce[math.min(TEAM[new],TEAM[old])..":"..math.max(TEAM[new],TEAM[old])]>=T+10) end
local RUN=run run=function(acts) local pairsSeen={} for _,a in ipairs(acts or {}) do
  if a.act=="CEDE" then eq(world.CityOwner(a.x,a.y),a.from,"the city to hand over") assert(not DEAD[a.to] and not DEAD[a.from]) end
  if a.act=="JOIN" then joins=joins+1 local k=TEAM[a.by]..">"..a.team assert(not pairsSeen[k],"joined twice in one turn") pairsSeen[k]=true assert(not DEAD[a.by] and S.joining and not War.HasHuman(world,TEAM[a.by]) and T>=War.TruceEnd(S,world,a.by,a.team),"a wrong join") assert(#War.Members(world,a.team)>0 and not War.Between(S,world,a.by,War.Members(world,a.team)[1]),"joins again") end
  if a.act=="ATTACK" then wars=wars+1 local n=0 for _,c in ipairs(War.Crises(S)) do if c.state=="WAR" then n=n+1 end end assert(n>0,"war without a crisis") end
 end RUN(acts) end
for t=1,110 do
 REFUSE=rnd(4)==0 NOGIFT=rnd(4)==0
 for i=1,3 do POWER[rnd(12)]=rnd(400) end if rnd(3)==0 then GOLD[rnd(12)]=rnd(2500) end
 turn() sound()
 for i=1,rnd(6) do      -- anybody clicks anything, mostly something that could be
  local p=rnd(12) local c=C[rnd(#C)+1] local k={Do=DOES[rnd(6)+1],X=c.x,Y=c.y,Id=S.crisis and S.crisis.nextId-1-rnd(3) or 0}
  local mine=War.Claims(S,world,p) if #mine>0 and rnd(3)>0 then local m=mine[rnd(#mine)+1] k.X,k.Y=m.x,m.y end
  if rnd(15)==0 then k.X=nil k.Id=nil elseif rnd(15)==0 then k.X="a" k.Id="b" end
  if HUM[p] then local before=War.Pack(S) local can=War.CanDemand(S,world,p,k.X,k.Y) local buy=War.CanBuildClaim(S,world,p,k.X,k.Y) local ok=cmd(p,k) if not ok then eq(War.Pack(S),before,"a refused click") end
   if k.Do=="DEMAND" then eq(ok,can) if ok then asks=asks+1 local e=S.crisis.list[#S.crisis.list] assert(world.Capital(e.owner)~=e.x..":"..e.y) end eq(cmd(p,k),false,"a second demand") elseif k.Do=="CLAIM" then eq(ok,buy) eq(cmd(p,k),false,"a second claim") end end
  sound()
 end
 if rnd(14)==0 then local a,b=rnd(12),rnd(12) if TEAM[a]~=TEAM[b] and not DEAD[a] and not DEAD[b] and not War.Between(S,world,a,b) then begin(a,b) sound() end end
 for _,w in ipairs(S.wars) do if rnd(3)==0 then local a,b=War.Members(world,w.teams[1])[1],War.Members(world,w.teams[2])[1] if a and b then if rnd(2)==0 then a,b=b,a end kill(a,b,rnd(4)) local cs=world.Cities(b) if #cs>0 and rnd(4)==0 then local c=cs[rnd(#cs)+1] take(a,c.x,c.y) if #cs==1 then DEAD[b]=true end end end end end
 if rnd(5)==0 and #S.wars>0 then local w=S.wars[rnd(#S.wars)+1] local p=War.Members(world,w.teams[1+rnd(2)])[1] if p then War.Ask(S,world,p,w.id,rnd(2)==0) end end
 if rnd(60)==0 then local p=rnd(12) if not DEAD[p] and #world.Majors()>4 then DEAD[p]=true for _,c in ipairs(C) do if c.p==p then local o=world.Majors() c.p=o[rnd(#o)+1] end end end end
 if rnd(50)==0 then local i=rnd(#C)+1 if not C[i].cap and #C>12 then table.remove(C,i) end end
 if rnd(40)==0 then HUM[rnd(12)]=nil end
 if rnd(25)==0 then FRIEND[rnd(12)..":"..rnd(12)]=rnd(2)==0 ALLY[rnd(12)..":"..rnd(12)]=rnd(2)==0 end
 guards=math.max(guards,#War.Protected(S,world)) sound() TRACE[#TRACE+1]=check()
end
for _,n in ipairs(S.crisis and S.crisis.saved or {}) do guards=guards+1000 end
SUM=string.format("%d,%d,%d,%d,%d",gives,wars,joins,guards%1000,math.floor(guards/1000))
'''
# A plain war with everything off must come out the same as without this file.
PLAIN = r'''S.on=ON POWER={} S.power=nil local o={} T=20 begin(GER,POL) take(GER,101,46) kill(GER,POL,5) for i=1,70 do turn() if i==15 then War.Ask(S,world,GER,1) end if i==40 then begin(RUS,OTT) end o[#o+1]=War.Pack(S) end assert(not S.crisis and not S.revenge) return table.concat(o)'''

bad = pretend.report({n: START + c for n, c in T.items()})
def show(name, wrong, text=''):
    global bad
    bad += bool(wrong); print('FAIL ' if wrong else 'ok   ', name, text)
games = pretend.many([('SEED=%d' % n, 'do ' + FUZZ + ' end', 'return SUM') for n in range(1, 301)])
wrong = [(n, e) for n, (e, _) in enumerate(games, 1) if e]
tot = [sum(int(o.split(',')[i]) for e, o in games if not e) for i in range(5)]
show('300 made-up games: %d cities handed over, %d wars tried after a refusal, %d joins tried, %d protections, %d cities kept' % tuple(tot), wrong or not all(tot), wrong[:5] or '')
SAME = FUZZ + ' SUM=table.concat(TRACE)'
twice = pretend.many([('SEED=%d' % (i // 2 + 1), 'do ' + SAME + ' end', 'return SUM') for i in range(60)])
show('the same game twice gives the same saved text', any(e for e, _ in twice) or any(twice[i] != twice[i + 1] for i in range(0, 60, 2)) or len({o for _, o in twice}) != 30)
FRESH = 'S=War.New() T=0 '      # the pretend world's first turn ran with all parts on
full, src = pretend.RULES, pretend.read('ReliveWarCrisis.lua')
off = [pretend.run('ON=%s' % on + PLAIN.join((' ' + FRESH, ''))) for on in ('nil', '{ambition=false}')]
pretend.RULES = full.replace(src, '-- not there')
without = [pretend.run('ON=%s' % on + PLAIN.join((' ' + FRESH, ''))) for on in ('nil', '{ambition=false}')]
pretend.RULES = full
show('with both parts off everything is as if this file did not exist', src not in full or off != without or any(e or not o for e, o in off), [e for e, _ in off if e] or '')
print('PROBLEMS' if bad else 'ALL CHECKS PASSED'); sys.exit(bool(bad))
