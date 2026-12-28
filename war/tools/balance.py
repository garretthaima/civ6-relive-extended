"""python -I war/tools/balance.py <64-bit lua51.dll> [games per policy, 24]: is the war system fair, and can it be cheated? Plays whole games outside Civ 6.

The rules are the real ones; everything around them is made up here. What the pretend world assumes (change the tables at the top of SIM to try something else):
- Time: 150 turns. Dice are only in here: each roll depends on seed, turn and countries, so two versions of a game stay comparable. The rules have no dice.
- Cities: the map's starting cities. Each country founds about two more in a game, 4 or 5 tiles from an own city (SETTLE=0: none). Terrain, sea and loyalty do not exist.
- Gold for each turn at the start: Germany 20, Italy 40, Britain 50 (from logs), France 40, Russia 35, America 40, the small ones 10 to 20 (guesses); it doubles in 60 turns and follows the number of cities (one that is added counts half). Start: 150 to 450.
- Armies: a country makes about one unit in 10 turns times its weight (Germany 1.5 ... Finland 0.5, +-20% in each game) up to a limit that grows. Computers also buy units with what they have above a reserve;
  one in three hoards. A unit costs two thirds of what a claim costs. Claims: 200, then 400 (turn 35) and 1000 (turn 95), up to 8 turns earlier or later.
- Fights: Civ 6's formula, 30 damage * e^(0.04 * difference in strength), so +2 (push for victory) is 8%. Strength rises from 40 to 70 in 120 turns. The side with fewer units at the front defends and has +HOME (2) for terrain; a city is always defended;
  whoever declared the war has +FIRST (2) for 5 turns; luck of -3 to +3 lasts 8 turns; human armies have +SKILL (3) for better play.
  How much two countries fight falls with the distance between them. A city falls by chance, more often the bigger the local superiority. No fronts, no transport, no air force.
- Computers start a war of their own now and then (AIWAR) against a weaker neighbour, as Civ 6 does. All countries have met; nobody has a friendship or an alliance.
- Players: Germany and Italy, one team, one mind. passive: only answers. sensible: demands and attacks with a clear advantage, gives back what it did not win when tension is high. greedy: demands and attacks whenever it can, keeps everything.
  The exploiting ones are described where they are defined (CHEATS).
So: how the rules answer to given behaviour is exact; how often something happens depends on these guesses."""
import os, sys, time, math
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pretend
from collections import defaultdict
SIM = r'''
HOME=HOME or 2 FIRST=FIRST or 2 SKILL=SKILL or 3 AIWAR=AIWAR or 40 SETTLE=SETTLE or 1 HWEIGHT=HWEIGHT or 1 END=END or 150
local floor,max,min,exp=math.floor,math.max,math.min,math.exp
function rnd(...) local h=20011+SEED*131 for i=1,select("#",...) do h=(h*48271+select(i,...)*7919+13)%2147483647 end h=(h*48271)%2147483647 return (h%100003)/100003 end
W={[0]=1.5,1.2,1.2,1.2,.8,1.4,1,.9,.8,.5,.5,1.4} INC={[0]=20,40,40,50,15,35,20,18,15,12,10,40} BASE={} U={} DMG={} LAG={} HOARD={}
function setup() for p=0,LAST do W[p]=W[p]*(.8+.4*rnd(1,p))*((HUM[p] and HWEIGHT) or 1) U[p]=max(2,floor(W[p]*5+.5)) DMG[p]=0 LAG[p]=floor(rnd(2,p)*17)-8 GOLD[p]=150+floor(rnd(3,p)*300) HOARD[p]=rnd(4,p)<.33 BASE[p]=#world.Cities(p) end end
function L(p) return 40+max(0,min(30,(T-LAG[p])/4)) end
function price(p) local t=T-LAG[p] return t<35 and 200 or t<95 and 400 or 1000 end
world.ClaimPrice=function(p) return floor(price(p)*(DEARER or 1)) end world.Strength=function(p) return floor(max(0,U[p]-DMG[p]/100)*L(p)) end
function unitcost(p) return floor(price(p)/1.5) end
function size(p) local n=#world.Cities(p)/BASE[p] return n>1 and 1+(n-1)*.5 or n end
function limit(p) return (6*W[p]*(1+T/50)+2)*(.4+.6*size(p)) end
function near(a,b) local d=999 for _,x in ipairs(world.Cities(a)) do for _,y in ipairs(world.Cities(b)) do d=min(d,world.Distance(x.x,x.y,y.x,y.y)) end end return d end
function reach(d) return d<=12 and 1 or d<=20 and .6 or d<=35 and .35 or d<=60 and .15 or .08 end
function buy(p,keep) while GOLD[p]-keep>=unitcost(p) and U[p]<limit(p)*1.5 do GOLD[p]=GOLD[p]-unitcost(p) U[p]=U[p]+1 end end
function power(team) local n=0 for _,p in ipairs(War.Members(world,team)) do n=n+world.Strength(p) end return n end
function wars(p) local n=0 for _,w in ipairs(S.wars) do if War.Side(w,world,p) then n=n+1 end end return n end
function bury() for _,p in ipairs(world.Majors()) do if #world.Cities(p)==0 then DEAD[p]=true U[p]=0 GOLD[p]=0 stat("dead",p) end end end
STATS={} function stat(k,...) STATS[#STATS+1]=table.concat({k,T,...}," ") end
function economy()
 for _,p in ipairs(world.Majors()) do
  GOLD[p]=GOLD[p]+floor(INC[p]*(1+T/60)*size(p))
  if U[p]<limit(p) then local n=.1*W[p]*size(p)*(1+T/100) if rnd(5,T,p)<n then U[p]=U[p]+1 end end
  DMG[p]=DMG[p]*.93
  if not HUM[p] then buy(p,wars(p)>0 and 60 or HOARD[p] and 3.5*price(p) or 250) end
  if SETTLE==1 and rnd(6,T,p)<.02*W[p] and #world.Cities(p)<BASE[p]+3 then local m=world.Cities(p) m=m[floor(rnd(7,T,p)*#m)+1]
   local x,y=m.x+floor(rnd(8,T,p)*11)-5,m.y+floor(rnd(9,T,p)*11)-5 local d=world.Distance(x,y,m.x,m.y) local free=d>=4 and d<=5 and x>0 and y>0
   for _,c in ipairs(C) do if world.Distance(x,y,c.x,c.y)<4 then free=false end end if free then C[#C+1]={p=p,x=x,y=y} end end
 end
end
function hurt(v,k,n) DMG[v]=DMG[v]+n while DMG[v]>=100 and U[v]>0 do DMG[v]=DMG[v]-100 U[v]=U[v]-1 kill(k,v) end if U[v]==0 then DMG[v]=0 end end
function fight()
 local share,sum={}, {}
 local list={} for _,w in ipairs(S.wars) do if not w.conference then for _,a in ipairs(War.Members(world,w.teams[1])) do for _,b in ipairs(War.Members(world,w.teams[2])) do local d=reach(near(a,b)) list[#list+1]={a=a,b=b,d=d,id=w.id} sum[a]=(sum[a] or 0)+d*(U[b]+1) sum[b]=(sum[b] or 0)+d*(U[a]+1) end end end end
 for n,f in ipairs(list) do local a,b,d=f.a,f.b,f.d if War.Get(S,f.id) and not DEAD[a] and not DEAD[b] then
  local na,nb=U[a]*d*(U[b]+1)/sum[a],U[b]*d*(U[a]+1)/sum[b]
  local function s(p) return L(p)+(War.Strong(S,p) and (BONUS or War.HOME.PUSH_STRENGTH) or 0)+(HUM[p] and not PLAIN and SKILL or 0) end
  local fresh=T-War.Get(S,f.id).start<=5 and FIRST or 0 local q=s(a)-s(b)+fresh+6*rnd(14,floor(T/8),f.id,a,b)-3+(na<nb and HOME or -HOME) local e=exp(.04*q) local bat=.3*d*min(na,nb)
  hurt(b,a,bat*30*e*(.6+.8*rnd(10,T,a,b))) hurt(a,b,bat*30/e*(.6+.8*rnd(11,T,a,b)))
  local function storm(x,y,nx,ny,q,k) local r=nx*q/(ny+1) if r>1 and nx>=1.5 and rnd(12+k,T,x,y)<d*min(.3,.04+.12*(r-1)) then
    local best,bd for _,c in ipairs(world.Cities(y)) do local z=999 for _,m in ipairs(world.Cities(x)) do z=min(z,world.Distance(m.x,m.y,c.x,c.y)) end if at(c.x,c.y).cap then z=z+4 end
     for _,g in ipairs(War.Get(S,f.id).goals) do if g.kind=="CITY" and g.x==c.x and g.y==c.y and War.Side(War.Get(S,f.id),world,x)==g.side then z=z-(HUM[x] and 25 or 8) end end if not best or z<bd then best,bd=c,z end end
    if best and bd<=60 then take(x,best.x,best.y) DMG[x]=DMG[x]+60 stat("fall",x,y) bury() end end end
  storm(a,b,na,nb,exp(.08*(s(a)-s(b)+fresh+6*rnd(14,floor(T/8),f.id,a,b)-3-HOME)),0) if not DEAD[a] and not DEAD[b] then storm(b,a,nb,na,exp(.08*(s(b)-s(a)-fresh-6*rnd(14,floor(T/8),f.id,a,b)+3-HOME)),1) end
 end end
end
function quarrels() if AIWAR==0 then return end for _,p in ipairs(world.Majors()) do if not HUM[p] and T>10 and wars(p)==0 and (S.fat[p] or 0)<20 and rnd(20,T,p)*10000<AIWAR and War.MayDeclare(S,world,p) then
 local best,br for _,o in ipairs(world.Majors()) do if TEAM[o]~=TEAM[p] and near(p,o)<=20 and T>=War.TruceEnd(S,world,p,TEAM[o]) then local r=power(TEAM[p])/(power(TEAM[o])+1) if r>=1.3 and (not br or r>br) then best,br=o,r end end end
 if best then begin(p,best) stat("aiwar",p,best) end end end end
-- What happened, for the numbers at the end.
local tell=War.Tell War.Tell=function(s,n) if n.result:match("^CRISIS") then local r=0 for _,e in ipairs(s.crisis.list) do if e.x==n.x and e.y==n.y and e.revenge then r=1 end end stat(n.result,n.by,n.from,r) elseif n.result=="AMBITION" then stat("ambition",n.by,n.key,n.gold) elseif n.result=="CLAIM_READY" then stat("claim",n.by) end tell(s,n) end
local beg=War.Begin War.Begin=function(s,world,a,b,j,h,pr) local rev=0 if j then for _,c in ipairs(War.Claims(s,world,a)) do if c.kind=="REVENGE" and TEAM[c.owner]==TEAM[b] then rev=1 end end end local w=beg(s,world,a,b,j,h,pr) stat("war",a,b,j and 1 or 0,pr and 1 or 0,rev,w.id) return w end
local seen=0 function collect() for i=seen+1,#ACTS do local a=ACTS[i] if a.act=="RESULT" then stat("result",a.by,a.from,a.key:match("^GOLD") and "gold" or "city",a.result,a.war) elseif a.act=="PEACE" then stat("peace",a.a,a.b) elseif a.act=="SPOILS" then stat("spoils",a.to,a.amount) elseif a.act=="PAY" then stat("pay",a.to,a.amount) end end seen=#ACTS end

-- ===== The two players
P={demand=1.6,fight=1.5,attack=1.7,keep="low",claims=true,measures=true,ambitions=true,yield=1.6,warfrom=20,rest=25}
POLICY={passive={demand=99,fight=99,attack=99,claims=false,measures=false,yield=99},sensible={},greedy={demand=.5,fight=1.05,attack=1.15,keep="all",rest=8,yield=3}}
function me() return DEAD[GER] and ITA or GER end
function mine(p) return TEAM[p]==TEAM[me()] end
function foes(o,attack)      -- strength to expect: the owner's side, whoever protects it, and half of those who would soon join
 local n,seen=power(TEAM[o]),{[TEAM[o]]=true}
 for _,g in ipairs(War.Protected(S,world)) do if g.of==o and g.team==TEAM[me()] and not seen[TEAM[g.by]] then seen[TEAM[g.by]]=true n=n+power(TEAM[g.by]) end end
 if attack and War.Listed(world.Civ(o)) then for _,q in ipairs(world.Majors()) do local i=War.Listed(world.Civ(q)) if i and not seen[TEAM[q]] and not mine(q) and War.STAGES[i].at<=War.Tension(S)+15 then n=n+world.Strength(q)*.5 end end end
 for _,w in ipairs(S.wars) do local s=War.Side(w,world,me()) if s and w.teams[3-s]~=TEAM[o] then n=n+power(w.teams[3-s]) end end return n end
function ratio(o,attack) return power(TEAM[me()])/(foes(o,attack)+1) end
function goals(w) local side=War.Side(w,world,me()) local list={} for _,o in ipairs(War.Members(world,w.teams[3-side])) do for _,c in ipairs(world.Cities(o)) do local d=999 for _,p in ipairs(War.Members(world,TEAM[me()])) do for _,m in ipairs(world.Cities(p)) do d=min(d,world.Distance(m.x,m.y,c.x,c.y)) end end
  if War.HasClaim(S,world,TEAM[me()],c.x,c.y) then d=d-20 end if WANTCITY and WANTCITY==c.x..":"..c.y then d=d-90 end list[#list+1]={o=o,x=c.x,y=c.y,d=d} end end
 table.sort(list,function(a,b) if a.d~=b.d then return a.d<b.d elseif a.x~=b.x then return a.x<b.x end return a.y<b.y end)
 for i=1,side==1 and 3 or 1 do local c=list[i] if c and c.d<=25 then War.AddGoal(S,world,me(),w.id,"CITY",c.o,c.x,c.y) end end
 local o=War.Members(world,w.teams[3-side])[1] if o then War.AddGoal(S,world,me(),w.id,"UNITS",o) end end
function held(w) local side,a,b=War.Side(w,world,me()),0,0 for _,k in ipairs(War.Keys(w.taken)) do local t=w.taken[k] local o=world.CityOwner(t.x,t.y) local s=o and War.Side(w,world,o) if s and s~=War.Side(w,world,t.from) then if s==side then a=a+1 else b=b+1 end end end return a,b end
function vote(w) local side=War.Side(w,world,me())
 if AIM=="WEST" or AIM=="TWO" or AIM=="ALGIERS" then local best={} for _,d in ipairs(w.conference.demands) do if d.side==side and d.by==AIMER and d.kind=="CITY" and (AIM=="TWO" or AIM=="ALGIERS" and d.key==WANTCITY or AIM=="WEST" and (d.from==FRA or d.from==BRI)) then best[#best+1]=d end end
  table.sort(best,function(a,b) if a.against~=b.against then return a.against<b.against end return a.key<b.key end)
  for n=1,5 do for i=1,AIM=="TWO" and 2 or 1 do local d=best[i] if d and (AIM~="TWO" or #best>1) then for _,p in ipairs(War.Members(world,TEAM[me()])) do if #d.votes[side]<n then War.Vote(S,world,p,w.id,d.key,true) end end end end end
  for _,d in ipairs(w.conference.demands) do if d.kind=="CITY" and d.side==side then War.Keep(S,world,d.by,w.id,d.key,true) end end if #best>=(AIM=="TWO" and 2 or 1) then return end end
 for _,p in ipairs(War.Members(world,TEAM[me()])) do for pass=1,3 do for own=1,0,-1 do for _,d in ipairs(w.conference.demands) do if (d.side==side)==(own==1) and not (P.novote and own==1 and d.kind=="CITY") then
  local aim=(d.kind=="CITY" and 1 or 0)+pass+(own==1 and d.against or -1) while War.Votes(d,side)<aim and War.Vote(S,world,p,w.id,d.key,true) do end end end end end end
 for _,d in ipairs(w.conference.demands) do if d.kind=="CITY" and d.side==side then War.Keep(S,world,d.by,w.id,d.key,P.keep=="all" or P.keep=="low" and War.Tension(S)<30) end end end
function begun(a,b) if not War.Between(S,world,a,b) then begin(a,b) stat("declare",a,b) end end
function measures(p) local f=S.fat[p] or 0 if MEASURE then if p==TESTED and not DONEIT and f>=(LATE or 0) and MEASURE~="NONE" and cmd(p,{Do="MEASURE",Kind=MEASURE}) then DONEIT=true end return end
 if not P.measures or wars(p)==0 then return end local r=0 for _,w in ipairs(S.wars) do local s=War.Side(w,world,p) if s then r=power(TEAM[p])/(power(w.teams[3-s])+1) end end
 if f>=60 and cmd(p,{Do="MEASURE",Kind="PEACE"}) then return end if r>=.8 and f<50 and cmd(p,{Do="MEASURE",Kind="PUSH"}) then return end
 if f>=25 and GOLD[p]>=10*War.RationPrice(world,p) then cmd(p,{Do="MEASURE",Kind="RATION"}) end end
function crises()
 for _,c in ipairs(War.Crises(S)) do
  if mine(c.owner) and c.state=="ASKED" and P.yield<90 then local r=power(TEAM[c.by])/(power(TEAM[c.owner])+1) cmd(c.owner,{Do=r>=P.yield and "YIELD" or "REFUSE",Id=c.id})
   if P.shuffle then local t=War.Members(world,TEAM[c.owner]) local other=t[1]==c.owner and t[2] or t[1] if other and other~=c.owner then at(c.x,c.y).p=other stat("shuffle",c.owner) end end
  elseif mine(c.by) and c.state=="REFUSED" then if ratio(c.owner,true)>=P.fight then cmd(c.by,{Do="FIGHT",Id=c.id}) else cmd(c.by,{Do="BACKDOWN",Id=c.id}) end end end end
function diplomacy() for _,w0 in ipairs({unpack(S.wars)}) do local w=War.Get(S,w0.id) local side=w and War.Side(w,world,me()) if side then
  if w.conference then vote(w) else
   if not w.set and T-w.start<=1 then goals(w) w=War.Get(S,w0.id) end
   local got,lost=held(w) local f=War.Worst(S,world,TEAM[me()]) local r=power(w.teams[side])/(power(w.teams[3-side])+1)
   if P.phony and w.id==PHONY then local a=w.asks[3-side] if a and not a.answer then War.Answer(S,world,me(),w.id,false) end
   else local a=w.asks[3-side] local good=got>=2 or got>lost and r<1.2 or f>=60 or lost>got and r<1 or T-w.start>40
    if P.keep=="all" then good=f>=80 or lost>got and r<.7 or got>=3 end if P.demand==99 then good=true end if P.farm then good=got>=1 end
    local quit=WANTCITY and AIM~='BACK' and not w.taken[WANTCITY] and mine(at(tonumber(WANTCITY:match('^%d+')),tonumber(WANTCITY:match('%d+$'))).p) if quit or WANTCITY and w.taken[WANTCITY] and got>0 then good=true end
    if a and not a.answer then War.Answer(S,world,me(),w.id,good or got>=lost and f>=40) elseif good then War.Ask(S,world,me(),w.id,(quit or P.farm or got==0 and (r<.8 or f>=50)) and true or false) end end end end end end
function claimed() for _,p in ipairs(War.Members(world,TEAM[me()])) do local l=War.Claims(S,world,p) for _,c in ipairs(l) do if (not WANTCITY or WANTCITY==c.x..":"..c.y or AIM~="HISTORIC") and War.CanDemand(S,world,p,c.x,c.y) then local mood=War.CrisisMood(S,world,p,c.x,c.y)
  if P.demand<90 and (mood=="GIVE" or not P.safe and ratio(c.owner)>=P.demand) then if cmd(p,{Do="DEMAND",X=c.x,Y=c.y}) then stat("mood",p,mood) return end end end end end end
function claims() if not P.claims then return end for _,p in ipairs(War.Members(world,TEAM[me()])) do if GOLD[p]>=world.ClaimPrice(p)*(P.eager and 1 or 1.3) and #War.Claims(S,world,p)<(P.eager and 3 or 1) and not War.ClaimBuilding(S,world,p) then local best,br
  for _,o in ipairs(world.Majors()) do if not mine(o) and #world.Cities(o)>1 then local r=ratio(o) if r>=1.6 and (not br or r>br) then for _,c in ipairs(world.Cities(o)) do if War.CanBuildClaim(S,world,p,c.x,c.y) then best,br={c.x,c.y},r end end end end end
  if best and cmd(p,{Do="CLAIM",X=best[1],Y=best[2]}) then stat("built",p) end end end end
function STATSDONE() return S.ambition and S.ambition.who[AIMER] and S.ambition.who[AIMER].done[AIM] end
function ambitions() if not P.ambitions then return end for _,p in ipairs(War.Members(world,TEAM[me()])) do if (not AIM or p==AIMER and not STATSDONE()) and War.CanSwap(S,world,p) and not (War.Ambition(S,p) and War.AmbitionProgress(S,world,p).possible) then
  local o=War.AmbitionOffers(S,world,p) local pick=o[1] for _,k in ipairs(o) do if k.key==(AIM or "CRISIS") then pick=k end end if AIM and pick and pick.key~=AIM then pick=nil end
  if AIM and not pick and T>1 and not FORCED then FORCED=true S.ambition=S.ambition or {who={},lost={},america={},guard={},watch={}} S.ambition.who[p]={key=AIM,since=T,done={}} stat("choose",p,AIM) stat("hidden",p) elseif pick and cmd(p,{Do="AMBITION",Key=pick.key}) then stat("choose",p,pick.key) end end end end
LASTWAR=0
function attack() if wars(me())>0 then LASTWAR=T return end if P.attack>90 or T<P.warfrom or T-LASTWAR<P.rest or not War.MayDeclare(S,world,me()) then return end for _,c in ipairs(War.Crises(S)) do if mine(c.by) then return end end
 local best,br for _,o in ipairs(world.Majors()) do if not mine(o) and T>=War.TruceEnd(S,world,me(),TEAM[o]) and not (P.only and not P.only[o]) then local a,d=me(),near(me(),o) for _,p in ipairs(War.Members(world,TEAM[me()])) do if near(p,o)<d then a,d=p,near(p,o) end end
  local r=ratio(o,true)*(d<=12 and 1 or d<=20 and .85 or .5) if P.only and not AIM then r=ratio(o,true) end if r>=P.attack and (not br or r>br) then best,br={a,o},r end end end
 if best then begun(best[1],best[2]) end end
function spend() for _,p in ipairs(War.Members(world,TEAM[me()])) do buy(p,P.hoard and wars(p)==0 and 99999 or wars(p)>0 and 40 or P.claims and world.ClaimPrice(p)*1.3 or 100) end end
function players() if DEAD[GER] and DEAD[ITA] then return end diplomacy() crises() for _,p in ipairs(War.Members(world,TEAM[me()])) do measures(p) end if CHEAT then CHEAT() end ambitions() claimed() claims() attack() spend() end
function round() turn() bury() if not (DEAD[GER] and DEAD[ITA]) then players() end quarrels() fight() economy() collect() end
function finish() local h,c,g,r=0,0,0,0 for _,p in ipairs({GER,ITA}) do if not DEAD[p] then c=c+#world.Cities(p) g=g+GOLD[p] end end for p=0,LAST do if not DEAD[p] then if p<2 then h=h+world.Strength(p) else r=r+world.Strength(p) end end end stat("final",c,g,h,r) return table.concat(STATS,"\n") end
'''
GAME = r'''
for k,v in pairs(POLICY[WHO] or {}) do P[k]=v end for k,v in pairs(TWEAK or {}) do P[k]=v end
setup()
for i=1,END do round() local f=0 for _,w in ipairs(S.wars) do if War.Side(w,world,me()) then f=f+1 end end stat("turn",War.Tension(S),f,#S.wars) end
local out=finish() return out.."\nsaved 0 "..(TRACE and War.Pack(S):gsub("%s","_") or #War.Pack(S))
'''
# One war between two countries, everybody else gone. A is the one who attacks; RATIO is A's army in percent of B's. TESTED plays by hand, MEASURE is what it chooses.
DUEL = r'''
S.joining=false AIWAR=0 SETTLE=0 PLAIN=true TEAM[ITA]=21 setup() for p=0,LAST do HUM[p]=false if p~=A and p~=B then DEAD[p]=true end end T=T+START turn()
W[A]=1 W[B]=1 INC[A]=30 INC[B]=30 LAG[A]=0 LAG[B]=0 GOLD[A]=300 GOLD[B]=300 HOARD[A]=false HOARD[B]=false DMG[A]=0 DMG[B]=0 BASE[A]=3 BASE[B]=3 U[B]=8 U[A]=floor and 0 or math.floor(8*RATIO/100+.5) W[A]=RATIO/100
if TESTED then HUM[TESTED]=true me=function() return TESTED end end
local before=#world.Cities(A) begin(A,B)
for i=1,130 do turn() bury() if DEAD[A] or DEAD[B] then break end collect() if #S.wars==0 then break end if TESTED then diplomacy() measures(TESTED) buy(TESTED,60) end fight() economy() end
collect() bury()
local function val(p) return DEAD[p] and 0 or #world.Cities(p)*800+math.max(0,U[p]-DMG[p]/100)*200+GOLD[p] end
local pay=0 for _,d in ipairs(S.pay) do pay=pay+(d.to==A and 1 or -1)*300 end
return table.concat({(#world.Cities(A)-before)*10+math.floor(pay/300),DEAD[A] and 1 or DEAD[B] and 2 or 0,math.floor(val(A)+pay),math.floor(val(B)-pay),T-START,DONEIT and 1 or 0}," ")
'''.replace('U[A]=floor and 0 or math', 'U[A]=math')

def game(seed, who='sensible', tweak='', before='', trace=False, extra=''):
    return ('SEED=%d WHO="%s" TWEAK={%s} TRACE=%s %s' % (seed, who, tweak, str(trace).lower(), before), SIM, extra, GAME)
def duel(seed, a, b, ratio, start, tested=None, measure=None, before=''):
    return ('SEED=%d A=%s B=%s RATIO=%d START=%d TESTED=%s MEASURE=%s %s' % (seed, a, b, ratio, start, tested or 'nil', '"%s"' % measure if measure else 'nil', before), SIM, DUEL)
def play(jobs):
    out = []
    for err, text in pretend.many(jobs):
        if err: raise SystemExit('A pretend game broke: ' + err)
        out.append(text)
    return out
def rows(text): return [[int(x) if x.lstrip('-').isdigit() else x for x in l.split(' ')] for l in text.split('\n')]
def pct(a, b): return 100.0 * a / b if b else float('nan')
def med(v): v = sorted(v); return v[len(v) // 2] if v else float('nan')
def mean(v): return sum(v) / len(v) if v else float('nan')
PAIRS = [('FRA', 'GER'), ('GER', 'FRA'), ('AUS', 'RUS'), ('RUS', 'AUS'), ('OTT', 'AUS'), ('AUS', 'OTT')]
NAMES = 'Germany Italy France Britain Poland Russia Austria Ottomans Spain Norway Finland America'.split()

def duels(n, before=''):      # the winner is who ends with more cities than before, and if nobody does, who gets gold at the conference
    out = [tuple(map(int, t.split())) for t in play([duel(9000 + i, *PAIRS[i % 6], 100, (20, 80)[i // 6 % 2], before=before) for i in range(n)])]
    won, lost = sum(o[0] > 0 for o in out), sum(o[0] < 0 for o in out)
    return pct(won, n), pct(lost, n), med([o[4] for o in out])
def home(k, before='', ratios=(55, 80, 100, 125, 180)):
    """Every situation: one war played k times without a measure and with each of them, the dice being the same."""
    spots = [(a, b, r, st, side) for a, b in PAIRS[::2] for r in ratios for st in (20, 80) for side in (0, 1)]
    kinds = ['NONE', 'RATION', 'PUSH', 'PEACE']
    out = iter(play([duel(100 * n + i, a, b, r, st, (a, b)[side], m, before) for n, (a, b, r, st, side) in enumerate(spots) for m in kinds for i in range(k)]))
    best, gains = defaultdict(int), defaultdict(list); behind = helped = 0; used = 0
    for a, b, r, st, side in spots:
        got = {m: [list(map(int, next(out).split())) for _ in range(k)] for m in kinds}
        v = {m: mean([(o[2] - o[3]) * (1, -1)[side] for o in got[m]]) for m in kinds}
        used += any(o[5] for m in kinds for o in got[m])
        top = max(kinds, key=lambda m: v[m]); best[top] += 1
        for m in kinds[1:]: gains[m, 'behind' if (r < 100) == (side == 0) and r != 100 else 'ahead' if r != 100 else 'even'].append(v[m] - v['NONE'])
        if r != 100 and (r < 100) == (side == 0): behind += 1; helped += top != 'NONE' and v[top] > v['NONE'] + 100
    n = len(spots)
    return {m: pct(best[m], n) for m in kinds}, pct(helped, behind), {k: mean(v) for k, v in gains.items()}, pct(used, n)

class Seen:
    """Numbers of many games."""
    def __init__(self, texts):
        self.n = len(texts); self.end = defaultdict(int); self.pc = defaultdict(int); self.start = defaultdict(int); self.tension = defaultdict(list)
        self.join, self.harsh, self.revenge, self.built, self.used = defaultdict(list), 0, 0, 0, 0
        self.cities, self.gold, self.share, self.foes, self.dead, self.war, self.lost, self.won, self.paid, self.mood, self.rows = [], [], [], [], 0, [], [], [], [], defaultdict(int), []
        for t in texts:
            r = rows(t); self.rows.append(r); harsh = None; rev = False; joined = {}; most = turns = won = lost = 0; paid = 0
            for e in r:
                k = e[0]
                if k in ('CRISIS_CEDED', 'CRISIS_BACKED', 'CRISIS_WAR', 'CRISIS_OVER'):
                    self.end[k] += 1; self.pc[k, e[2] < 2] += 1
                if k == 'CRISIS_CEDED':
                    if e[2] < 2: won += 1
                    if e[3] < 2: lost += 1
                if k == 'CRISIS_ASKED': self.start[(NAMES[e[2]] if e[2] > 1 else 'players', 'players' if e[3] < 2 else NAMES[e[3]])] += 1; rev = rev or harsh and e[4] == 1 or rev
                if k == 'mood': self.mood[e[3]] += 1
                if k == 'result' and e[4] == 'city' and e[5] in ('WON', 'KEPT') and e[1] <= 120: harsh = True
                if k == 'result' and e[4] == 'city' and e[5] in ('WON', 'KEPT'): won += e[2] < 2; lost += e[3] < 2
                if k == 'war':
                    if e[4] and e[3] < 2: joined.setdefault(e[2], e[1])
                    if e[5] and e[6] and harsh: rev = True
                if k in ('pay', 'spoils') and e[2] < 2: paid += e[3]
                if k == 'turn': self.tension[e[1]].append(e[2]); most = max(most, e[3]); turns += e[3] > 0
                if k == 'final': self.cities.append(e[2]); self.gold.append(e[3]); self.share.append(pct(e[4], e[4] + e[5])); self.dead += e[2] == 0
            self.built += any(e[0] == 'built' for e in r); self.harsh += bool(harsh); self.revenge += bool(harsh and rev)
            for p, at in joined.items(): self.join[p].append(at)
            self.foes.append(most); self.war.append(turns); self.won.append(won); self.lost.append(lost); self.paid.append(paid)
    def ends(self, side=None):
        n = [self.end[k] if side is None else self.pc[k, side] for k in ('CRISIS_CEDED', 'CRISIS_BACKED', 'CRISIS_WAR')]
        return [pct(x, sum(n)) for x in n] + [sum(n)]

AIMS = {      # key: (who, big, how a player who works on it behaves)
    'HISTORIC': ('GER', True, 'WANTCITY="101:46"', 'demand=.5,fight=1,attack=1.2,only={[4]=true},rest=5,keep="all"'), 'HISTORIC ': ('ITA', True, 'WANTCITY="92:37"', 'demand=.5,fight=1,attack=1.2,only={[6]=true},rest=5,keep="all"'),
    'ALGIERS': ('ITA', True, 'WANTCITY="69:23"', 'attack=.9,only={[2]=true},rest=5,warfrom=10,keep="all"'), 'WEST': ('GER', True, '', 'attack=.9,only={[2]=true,[3]=true},rest=5,warfrom=10'),
    'TWO': ('GER', True, '', 'attack=1.2,rest=5,warfrom=10'), 'CRISIS': ('GER', False, '', 'demand=.8,fight=1.2,attack=1.4,eager=true'),
    'BACK': ('ITA', False, 'BEFORE=function() run({{act="CEDE",x=86,y=40,from=ITA,to=AUS}}) end WANTCITY="86:40"', 'demand=.5,fight=1,attack=1.2,only={[6]=true},rest=5,warfrom=10'),
    'FIFTEEN': ('GER', False, '', 'attack=1.1,rest=3,warfrom=10'),
}
def aims(n, before=''):
    out = {}
    jobs = [game(300 + i, 'sensible', tweak, 'AIM="%s" AIMER=%s %s %s' % (key.strip(), who, how, before), extra='if BEFORE then BEFORE() end') for key, (who, big, how, tweak) in AIMS.items() for i in range(n)]
    texts = iter(play(jobs))
    for key in AIMS:
        t = []
        for _ in range(n):
            r = rows(next(texts)); a = [e[1] for e in r if e[0] == 'choose']; b = [e[1] for e in r if e[0] == 'ambition' and e[3] == key.strip() and e[2] < 2]
            t.append(b[0] - a[0] if a and b else 999)
        done = [x for x in t if x < 999]; out[key] = (med(t), pct(len(done), n), med(done) if done else 0)
    return out

CHEATS = {      # name: (tweaks, Lua before the game, what it tries). All start from the sensible player.
    'salami': ('safe=true,attack=99,fight=99,eager=true', '', 'only demands that "will give in", claims right after another, never a war'),
    'bluffer': ('demand=0,fight=99,attack=99,eager=true', '', 'demands always, backs down after every refusal'),
    'phony war': ('phony=true', 'CHEAT=function() if not PHONY and T>=5 and not DEAD[FIN] then begin(GER,FIN) PHONY=S.wars[#S.wars].id end end', 'a war with far Finland that never ends, so that nobody can demand anything'),
    'shuffle': ('shuffle=true', '', 'hands a demanded city to the teammate'),
    'loot': ('farm=true,attack=1.2,rest=1,warfrom=10,only={[6]=true,[7]=true,[8]=true,[10]=true}', '', 'wars against countries in no list, peace without demands after one city, for the gold of the war contribution'),
    'grab': ('demand=.5,fight=1.05,attack=1.15,keep="all",rest=8,yield=3,novote=true', '', 'like greedy, but never pays for a city: it is kept anyway'),
    'bait': ('hoard=true,attack=99,yield=99', '', 'a small army and a full treasury, waits to be attacked and buys the army then'),
}
def cheats(n, before=''):
    names = list(CHEATS); texts = play([game(500 + i, 'sensible', CHEATS[c][0], before + ' ' + CHEATS[c][1]) for c in names for i in range(n)])
    return {c: Seen(texts[k * n:(k + 1) * n]) for k, c in enumerate(names)}
# The second game goes through every table the other way round and never saves in between: a hidden use of pairs, or something that is lost in saving, would show.
OTHER = r'''local real=pairs function pairs(t) local k={} for x in real(t) do k[#k+1]=x end table.sort(k,function(a,b) if type(a)==type(b) then return a>b end return type(a)=="number" end) local i=0 return function() i=i+1 if k[i]~=nil then return k[i],t[k[i]] end end end check=function() end'''
def same(n):
    who = ['sensible', 'greedy', 'passive']
    one = play([game(700 + i, who[i % 3], trace=True) for i in range(n)]); two = play([game(700 + i, who[i % 3], trace=True, extra=OTHER) for i in range(n)])
    return sum(a == b for a, b in zip(one, two)), n
def policies(n, before='', who=('passive', 'sensible', 'greedy')):
    texts = play([game(500 + i, w, before=before) for w in who for i in range(n)])
    return {w: Seen(texts[k * n:(k + 1) * n]) for k, w in enumerate(who)}, Seen(texts)

def main():
    start = time.time(); n = int(sys.argv[2]) if len(sys.argv) > 2 else 24; table = []
    def line(check, target, value, ok): table.append((check, target, value, 'ok' if ok else 'NOT OK'))
    won, lost, turns = duels(8 * n)
    line('1 equal war: attacker wins, of those with a winner', '40-60%', '%.0f%% (attacker %.0f%%, defender %.0f%%, nobody %.0f%% of all; median %d turns)' % (pct(won, won + lost), won, lost, 100 - won - lost, turns), 40 <= pct(won, won + lost) <= 60)
    by, both = policies(n); e = both.ends()
    line('2 crises: give in / back down / war', 'each >= 15%', '%.0f / %.0f / %.0f%% of %d' % tuple(e), min(e[:3]) >= 15)
    best, helped, gains, used = home(max(4, n // 4))
    top = max(('RATION', 'PUSH', 'PEACE'), key=best.get)
    line('3 home front: best measure', 'none > 60%', ', '.join('%s %.0f%%' % (k.lower(), v) for k, v in best.items()), best[top] <= 60)
    line('3 home front: the weaker side has one that helps', 'yes', 'in %.0f%% of situations' % helped, helped >= 60)
    split = ', '.join('%s %d of %d' % (k, s.revenge, s.harsh) for k, s in by.items())
    v = pct(both.revenge, both.harsh); line('4 revenge after a harsh peace', '>= 50% of games', '%.0f%% of %d games (%s)' % (v, both.harsh, split), v >= 50)
    for k, (t, share, quick) in aims(max(8, n // 3)).items():
        big = AIMS[k][1]; lo, hi = (30, 60) if big else (15, 30)
        line('5 ambition %s (%s)' % (k.strip(), NAMES[('GER', 'ITA').index(AIMS[k][0])]), '%d-%d turns' % (lo, hi), ('%d turns' % t if t < 999 else 'mostly never') + ', reached in %.0f%% of games' % share + (', then after %d' % quick if share < 100 else ''), lo <= t <= hi)
    v = pct(by['sensible'].built, n); line('6 sensible player buys a claim', '20-60% of games', '%.0f%%' % v, 20 <= v <= 60)
    a, b = same(12); line('7 the same game twice', 'the same text', '%d of %d' % (a, b), a == b)
    w = [max(len(r[i]) for r in table) for i in range(4)]
    for r in table: print('  '.join(c.ljust(w[i]) for i, c in enumerate(r)))
    print('\nWhat a measure is worth (city 800, unit 200, gold 1), compared with none:', ', '.join('%s %s %+.0f' % (m.lower(), s, g) for (m, s), g in sorted(gains.items())))
    print('Crises by the players: give in %.0f, back down %.0f, war %.0f%% of %d; by computers: %.0f, %.0f, %.0f%% of %d' % tuple(both.ends(True) + both.ends(False)))
    print('\n%-10s %s' % ('', 'cities at the end, share of all armies, cities won / lost, turns at war, most wars at once, gold from rules, destroyed'))
    everybody = dict(by); everybody.update(cheats(max(6, n // 2)))
    for k, s in everybody.items(): print('%-10s %5.1f %4.0f%% %5.1f /%4.1f %5.0f %4.1f %6.0f %5.0f%%' % (k, mean(s.cities), mean(s.share), mean(s.won), mean(s.lost), mean(s.war), mean(s.foes), mean(s.paid), pct(s.dead, s.n)), CHEATS.get(k, ('', '', ''))[2])
    for k, s in by.items():
        print('\n%s: tension at turn 25, 50, ... %s; joins against the players: %s' % (k, ' '.join('%.0f' % mean(s.tension[t]) for t in range(25, 151, 25)),
              ', '.join('%s %.0f%% (turn %d)' % (NAMES[p], pct(len(s.join[p]), s.n), med(s.join[p])) for p in sorted(s.join)) or 'nobody'))
        c = defaultdict(int)
        for (a, b), m in s.start.items():
            if a != 'players': c[a + ' > ' + b] += m
        print('  crises started by computers, for each game: %.1f, against the players %.1f; %s' % (sum(c.values()) / s.n, sum(m for k2, m in c.items() if k2.endswith('players')) / s.n, ', '.join('%s %.1f' % (k2, m / s.n) for k2, m in sorted(c.items(), key=lambda x: -x[1])[:6])))
    print('\n%d seconds' % (time.time() - start))
if __name__ == '__main__': main()
