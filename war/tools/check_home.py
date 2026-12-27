"""python -I war/tools/check_home.py <64-bit lua51.dll>: checks the home front and ambitions, rule by rule and in a few hundred made-up games."""
import os, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pretend
part = lambda *names: '\n'.join('do ' + pretend.read('ReliveWar%s.lua' % f) + '\nend' for f in names)
WITH_CRISIS, ALONE, WITHOUT = part('Rules', 'Crisis', 'Home'), part('Rules', 'Home'), part('Rules')
pretend.RULES = ALONE      # the crisis part has its own check; here its hook is called by hand
pretend.WORLD += r'''
function fresh(...) S=War.New() only(...) S.joining=false for p=0,LAST do HUM[p]=true end ACTS={} turn() end      -- everybody is a player, so nobody acts unasked
function measure(p,k) return cmd(p,{Do="MEASURE",Kind=k}) end
function why(p,k) local ok,r=War.CanMeasure(S,world,p,k) return ok and "yes" or r end
function aim(p,k) return cmd(p,{Do="AMBITION",Key=k}) end
function keys(p) local t={} for _,o in ipairs(War.AmbitionOffers(S,world,p)) do t[#t+1]=o.key end return table.concat(t," ") end
function set(p,k) S.ambition=S.ambition or {who={},lost={},america={},guard={},watch={}} S.ambition.who[p]={key=k,since=T,done={}} end
function key(p) return (War.Ambition(S,p)) end
function done(p,k) return War.AmbitionsDone(S,p)[k]~=nil end
function have(p) return War.AmbitionProgress(S,world,p).have end
function count(act,f) local n=0 for _,a in ipairs(ACTS) do local ok=a.act==act for k,v in pairs(f or {}) do ok=ok and a[k]==v end if ok then n=n+1 end end return n end
function peace(a,b,by) local w=War.Between(S,world,a,b) S.fat[b]=100 w.start=math.min(w.start,T-10) War.Ask(S,world,a,w.id) turn() w=War.Between(S,world,a,b) assert(w.conference,"no conference") return w end      -- opens the conference
'''
home = {
 'measures need a war, and 25 fatigue or 15 turns of it': 'eq(why(FRA,"PUSH"),"NOWAR") S.fat[FRA]=60 eq(why(FRA,"PUSH"),"NOWAR") S.fat[FRA]=0 begin(GER,FRA) eq(why(FRA,"PUSH"),"EARLY") S.fat[FRA]=24 eq(why(FRA,"PUSH"),"EARLY") S.fat[FRA]=25 eq(why(FRA,"PUSH"),"yes") for i=1,14 do turn() S.fat[FRA]=0 end eq(why(FRA,"PUSH"),"EARLY") turn() S.fat[FRA]=0 eq(why(FRA,"PUSH"),"yes")',
 'the 15 turns go on through several wars': 'begin(GER,FRA) turn(10) begin(BRI,FRA) table.remove(S.wars,1) turn(5) S.fat[FRA]=0 eq(why(FRA,"PEACE"),"yes") S.fat[BRI]=0 eq(why(BRI,"PEACE"),"EARLY")',
 'reasons, and nonsense from a screen': 'begin(GER,FRA) S.fat[FRA]=30 for _,k in ipairs({"X","",5,"used"}) do eq(measure(FRA,k),false) end eq(measure(FRA,nil),false) eq(why(FRA,"X"),"KIND") GOLD[FRA]=14 eq(why(FRA,"RATION"),"GOLD") GOLD[FRA]=15 eq(why(FRA,"RATION"),"yes") eq(why(99,"PUSH"),"GONE") eq(measure(FRA,"PUSH"),true) eq(why(FRA,"PUSH"),"RUNNING") eq(why(FRA,"RATION"),"RUNNING") S.on=nil eq(why(FRA,"PUSH"),"OFF")',
 'rationing halves fatigue and carries the half': 'begin(GER,FRA) S.fat[FRA]=40 eq(measure(FRA,"RATION"),true) turn() eq(S.fat[FRA],40) turn() eq(S.fat[FRA],41) War.Tire(S,FRA,5) eq(S.fat[FRA],43) War.Tire(S,FRA,1) eq(S.fat[FRA],44) turn(8) eq(S.fat[FRA],48) eq(War.Measure(S,FRA).kind,nil) turn() eq(S.fat[FRA],49)',
 'rest and relief are not halved': 'begin(GER,FRA) S.fat[FRA]=40 measure(FRA,"RATION") War.Tire(S,FRA,-1) eq(S.fat[FRA],39) War.Tire(S,FRA,-5) eq(S.fat[FRA],34)',
 'ten turns of rationing cost ten payments': 'begin(GER,FRA) S.fat[FRA]=40 measure(FRA,"RATION") eq(GOLD[FRA],285) turn(9) eq(GOLD[FRA],150) eq(War.Measure(S,FRA).kind,"RATION") turn(5) eq(GOLD[FRA],150) eq(count("CHARGE",{from=FRA}),10)',
 'the price follows the number of cities': 'begin(GER,FRA) S.fat[FRA]=40 measure(FRA,"RATION") take(GER,78,36) g=GOLD[FRA] turn() eq(GOLD[FRA],g-10)',
 'rationing stops when it cannot be paid, and is used up': 'begin(GER,FRA) S.fat[FRA]=40 GOLD[FRA]=44 measure(FRA,"RATION") turn() eq(GOLD[FRA],14) turn() eq(GOLD[FRA],14) eq(War.Measure(S,FRA).kind,nil) eq(say("NORATION").by,FRA) eq(why(FRA,"RATION"),"USED") f=S.fat[FRA] turn() eq(S.fat[FRA],f+1)',
 'gold that is already spent this turn does not pay for rations': 'begin(GER,FRA) S.fat[FRA]=40 GOLD[FRA]=34 measure(FRA,"RATION") S.pay={{from=FRA,to=BRI,left=5}} turn() eq(GOLD[FRA],9) eq(War.Measure(S,FRA).kind,nil)',
 'a push: stronger for 10 turns, and 5 more fatigue for the team': 'begin(FRA,GER) S.fat[GER]=30 S.fat[ITA]=0 S.fat[FRA]=0 eq(War.Strong(S,GER),false) measure(GER,"PUSH") eq(War.Strong(S,GER),true) eq(War.Strong(S,ITA),false) turn(9) eq(War.Strong(S,GER),true) eq(S.fat[GER],84) eq(S.fat[ITA],54) eq(S.fat[FRA],9) turn() eq(War.Strong(S,GER),false) eq(S.fat[GER],90) turn() eq(S.fat[GER],91)',
 'a push next to a teammate that rations': 'begin(FRA,GER) S.fat[GER]=30 S.fat[ITA]=30 measure(GER,"PUSH") measure(ITA,"RATION") turn(10) eq(S.fat[GER],90) eq(S.fat[ITA],60)',
 'two teammates push: 10 more for both': 'begin(FRA,GER) S.fat[GER]=30 S.fat[ITA]=30 measure(GER,"PUSH") measure(ITA,"PUSH") turn(5) eq(S.fat[GER],85) eq(S.fat[ITA],85)',
 'each measure once until peace with everybody': 'begin(GER,FRA) begin(BRI,FRA) S.fat[FRA]=30 measure(FRA,"PUSH") eq(measure(FRA,"PUSH"),false) turn(10) eq(why(FRA,"PUSH"),"USED") table.remove(S.wars,1) turn() S.fat[FRA]=30 eq(why(FRA,"PUSH"),"USED") S.wars={} turn() begin(GER,FRA) S.fat[FRA]=30 eq(why(FRA,"PUSH"),"yes")',
 'a peace between two turns starts a new period too': 'begin(GER,FRA) S.fat[FRA]=30 measure(FRA,"PUSH") S.wars={} begin(GER,FRA) eq(War.Strong(S,FRA),false) eq(why(FRA,"PUSH"),"yes")',
 'peace ends rationing and a push': 'begin(GER,FRA) S.fat[FRA]=30 S.fat[GER]=30 measure(FRA,"RATION") measure(GER,"PUSH") S.wars={} turn() g=GOLD[FRA] turn(3) eq(GOLD[FRA],g) eq(War.Strong(S,GER),false) eq(War.Measure(S,FRA).kind,nil)',
 'seeking peace: relief, and quiet requests to whoever was fought 10 turns': 'begin(GER,FRA) turn(5) begin(BRI,FRA) turn(5) S.fat[FRA]=40 eq(measure(FRA,"PEACE"),true) eq(S.fat[FRA],25) a=War.Between(S,world,GER,FRA) b=War.Between(S,world,BRI,FRA) assert(a.asks[2] and a.asks[2].quiet) eq(b.asks[2],nil) p=a.points[FRA] eq(War.Answer(S,world,GER,a.id,false),true) eq(a.points[FRA],p)',
 'a refusal a short while ago does not keep the talks away': 'begin(GER,FRA) turn(10) S.fat[FRA]=40 w=S.wars[1] War.Ask(S,world,FRA,w.id) War.Answer(S,world,GER,w.id,false) t=w.asks[2].turn turn(3) w=S.wars[1] measure(FRA,"PEACE") eq(w.asks[2].turn,T) eq(w.asks[2].answer,nil) eq(w.asks[2].quiet,true)',
 'a computer that refuses the talks still takes an offer without demands': 'HUM[FRA]=false S.joining=false begin(GER,FRA) turn(10) S.fat[GER]=30 S.fat[FRA]=5 measure(GER,"PEACE") w=S.wars[1] eq(w.asks[1].answer,"NO") eq(War.CanAsk(S,world,GER,w.id),true) eq(War.Ask(S,world,GER,w.id,true),true) assert(w.agreed)',
 'seeking peace does not let anyone collect points for refusals again': 'HUM[FRA]=false S.joining=false begin(GER,FRA) turn(10) S.fat[GER]=30 S.fat[ITA]=30 S.fat[FRA]=5 local function P() local w=S.wars[1] return (w.points[GER] or 0)+(w.points[ITA] or 0) end local p=P() assert(War.Ask(S,world,GER,S.wars[1].id)) eq(P(),p+3) measure(GER,"PEACE") assert(War.Ask(S,world,GER,S.wars[1].id)) eq(P(),p+3) measure(ITA,"PEACE") assert(War.Ask(S,world,ITA,S.wars[1].id)) eq(P(),p+3) turn(10) S.fat[FRA]=5 p=P() assert(War.Ask(S,world,ITA,S.wars[1].id)) eq(P(),p+3)',
 'an own request that is still open becomes a quiet one': 'begin(GER,FRA) turn(10) S.fat[FRA]=40 w=S.wars[1] War.Ask(S,world,FRA,w.id) measure(FRA,"PEACE") w=S.wars[1] eq(w.asks[2].quiet,true) p=w.points[FRA] eq(War.Answer(S,world,GER,w.id,false),true) eq(w.points[FRA],p)',
 'whoever seeks peace cannot refuse, nor can a teammate, for 10 turns': 'begin(FRA,GER) turn(10) S.fat[GER]=40 S.fat[ITA]=0 measure(GER,"PEACE") w=S.wars[1] eq(War.Answer(S,world,FRA,w.id,false),true) turn(2) w=S.wars[1] eq(War.Ask(S,world,FRA,w.id),true) assert(w.agreed)',
 'a request that was waiting is accepted': 'begin(FRA,GER) turn(10) w=S.wars[1] War.Ask(S,world,FRA,w.id) S.fat[GER]=40 measure(GER,"PEACE") assert(w.agreed) turn() assert(S.wars[1].conference)',
 'after 10 turns it can refuse again': 'begin(FRA,GER) S.fat[GER]=40 measure(GER,"PEACE") turn(10) w=S.wars[1] eq(War.MayDeclare(S,world,ITA),true) War.Ask(S,world,FRA,w.id) eq(War.Answer(S,world,ITA,w.id,false),true) eq(w.agreed,nil)',
 'no new war for 10 turns, even after the peace came': 'begin(FRA,GER) S.fat[GER]=40 measure(GER,"PEACE") eq(War.MayDeclare(S,world,GER),false) eq(War.MayDeclare(S,world,ITA),false) eq(War.MayDeclare(S,world,FRA),true) S.wars={} turn(9) eq(War.MayDeclare(S,world,ITA),false) turn() eq(War.MayDeclare(S,world,ITA),true)',
 'declaring anyway brings the fatigue back and ends it': 'begin(FRA,GER) S.fat[GER]=40 S.fat[ITA]=30 measure(GER,"PEACE") eq(S.fat[GER],25) begin(ITA,POL) eq(S.fat[GER],40) eq(S.fat[ITA],30) eq(War.Measure(S,GER).kind,nil) eq(why(GER,"PEACE"),"USED") eq(say("BROKEWORD").by,GER) begin(ITA,SPA) eq(S.fat[GER],40)',
 'both teammates who sought peace pay': 'begin(FRA,GER) S.fat[GER]=40 S.fat[ITA]=30 measure(GER,"PEACE") measure(ITA,"PEACE") begin(ITA,POL) eq(S.fat[GER],40) eq(S.fat[ITA],30)',
 'being attacked, or drawn in by tension, costs nothing': 'begin(FRA,GER) S.fat[GER]=40 measure(GER,"PEACE") begin(POL,GER) eq(S.fat[GER],25) begin(GER,SPA,true) eq(S.fat[GER],25) eq(War.Measure(S,GER).kind,"PEACE")',
 'no more comes back than was taken': 'begin(FRA,GER) turn(15) S.fat[GER]=6 measure(GER,"PEACE") eq(S.fat[GER],0) begin(GER,POL) eq(S.fat[GER],6)',
 'at 100 the countdown goes on, whatever is chosen': 'begin(FRA,GER) S.wars[1].start=T-20 S.fat[GER]=100 measure(GER,"PEACE") eq(S.fat[GER],85) eq(S.wars[1].broken[2],T) S.wars[1].agreed=nil S.wars[1].asks={} turn(5) assert(S.wars[1].conference)',
 'a destroyed country leaves nothing behind': 'begin(FRA,GER) S.fat[GER]=40 measure(GER,"PUSH") DEAD[GER]=true turn() eq(S.home[GER],nil) eq(War.Strong(S,GER),false) f=S.fat[ITA] turn() eq(S.fat[ITA],f+1) eq(why(GER,"PUSH"),"GONE")',
 'a computer rations from 25 if it can pay for 10 turns': 'HUM[FRA]=false begin(GER,FRA) S.fat[FRA]=30 GOLD[FRA]=149 turn() eq(War.Measure(S,FRA).kind,nil) GOLD[FRA]=150 turn() eq(War.Measure(S,FRA).kind,"RATION") turn(12) eq(GOLD[FRA],0)',
 'a computer pushes while it wins and is below 35': 'HUM[FRA]=false begin(GER,FRA) S.fat[FRA]=30 kill(FRA,GER,5) S.fat[FRA]=30 turn() eq(War.Strong(S,FRA),true) fresh("home") GOLD[FRA]=0 HUM[FRA]=false begin(GER,FRA) kill(FRA,GER,5) S.fat[FRA]=35 turn() eq(War.Strong(S,FRA),false)',
 'a computer seeks peace from 75': 'HUM[FRA]=false begin(GER,FRA) S.fat[FRA]=73 GOLD[FRA]=0 turn() eq(War.Measure(S,FRA).kind,nil) turn() eq(War.Measure(S,FRA).kind,"PEACE") eq(S.fat[FRA],60)',
 'a computer does not promise peace in the turn in which it joins a war': 'for i=1,2 do fresh("home") HUM[BRI]=false GOLD[BRI]=0 begin(POL,BRI) S.fat[BRI]=80 S.joining=i==1 S.heat=60 begin(GER,FRA) turn() eq(War.Between(S,world,BRI,GER)~=nil,i==1) eq(War.Measure(S,BRI).kind,i==2 and "PEACE" or nil) end',
 'a computer does not bind or tire a player on its side': 'HUM[ITA]=false begin(FRA,GER) S.fat[ITA]=80 GOLD[ITA]=0 turn(3) eq(War.Measure(S,ITA).kind,nil) kill(ITA,FRA,9) S.fat[ITA]=30 turn() eq(War.Measure(S,ITA).kind,nil) GOLD[ITA]=300 turn() eq(War.Measure(S,ITA).kind,"RATION")',
}
ambition = {
 'offers: at most three, possible, one of them small, the same each time': 'eq(keys(GER),"HISTORIC WEST FIFTEEN") eq(keys(GER),"HISTORIC WEST FIFTEEN") eq(keys(ITA),"HISTORIC ALGIERS FIFTEEN") eq(keys(SPA),"TWO FIFTEEN") eq(keys(BRI),"TWO FIFTEEN") eq(keys(FRA),"HISTORIC TWO FIFTEEN") only("ambition","crisis") eq(keys(BRI),"TWO CRISIS PROTECT") eq(keys(SPA),"TWO CRISIS FIFTEEN")',
 'a city that is held already is no ambition': 'at(101,46).p=GER at(69,23).p=ITA eq(keys(GER),"WEST TWO FIFTEEN") eq(aim(GER,"HISTORIC"),false) assert(not keys(ITA):find("ALGIERS"),keys(ITA)) at(101,46).p=ITA assert(not keys(GER):find("HISTORIC"),keys(GER))',
 'only an offer can be chosen, one at a time': 'eq(aim(GER,"ALGIERS"),false) eq(aim(GER,"TWO"),false) eq(aim(GER,7),false) eq(aim(GER,nil),false) eq(aim(GER,"WEST"),true) eq(aim(GER,"WEST"),false) eq(aim(GER,"TWO"),false) eq(key(GER),"WEST") k,t=War.Ambition(S,GER) eq(t,T)',
 'swapping after 20 turns': 'aim(GER,"HISTORIC") turn(19) eq(select(2,War.CanSwap(S,world,GER)),"EARLY") eq(aim(GER,"TWO"),false) turn() eq(aim(GER,"HISTORIC"),false) eq(aim(GER,"TWO"),true) eq(key(GER),"TWO")',
 'a historic claim: 15 turns of peace while it is held': 'aim(GER,"HISTORIC") at(101,46).p=GER turn(14) eq(have(GER),14) eq(done(GER,"HISTORIC"),false) turn() eq(done(GER,"HISTORIC"),true) eq(key(GER),nil) eq(GOLD[GER],600) eq(War.AmbitionPoints(S,GER),10) n=say("AMBITION") eq(n.by,GER) eq(n.key,"HISTORIC") turn(3) eq(GOLD[GER],600)',
 'war or losing the city starts the 15 turns again': 'aim(GER,"HISTORIC") at(101,46).p=GER turn(9) begin(FRA,GER) S.wars={} turn() eq(have(GER),1) turn(3) at(101,46).p=POL turn() eq(have(GER),0) at(101,46).p=GER turn(14) eq(done(GER,"HISTORIC"),false) turn() eq(done(GER,"HISTORIC"),true)',
 'turns before the choice do not count': 'at(101,46).p=GER turn(30) eq(aim(GER,"HISTORIC"),false) set(GER,"HISTORIC") eq(have(GER),0) turn() eq(have(GER),1)',
 'a city given back at the peace does not count': 'w=begin(GER,POL) aim(GER,"HISTORIC") take(GER,101,46) w=peace(GER,POL) War.Keep(S,world,GER,w.id,"101:46",false) turn() eq(at(101,46).p,POL) turn(12) eq(have(GER),0)',
 'handing a city around in a team changes nothing': 'aim(ITA,"ALGIERS") at(69,23).p=ITA for i=1,15 do at(69,23).p=i%2==0 and ITA or GER turn() end eq(done(ITA,"ALGIERS"),true) eq(count("PAY"),1)',
 'the 10 points come once, in the next war': 'aim(GER,"HISTORIC") at(101,46).p=GER turn(15) w=begin(FRA,GER) eq(w.points[GER],10) eq(War.AmbitionPoints(S,GER),0) v=begin(GER,SPA) eq(v.points[GER],nil)',
 'each ambition once in a game': 'at(101,46).p=GER aim(GER,"HISTORIC") turn(10) eq(aim(GER,"HISTORIC"),false) eq(keys(GER),"WEST TWO FIFTEEN")',
 'a city of France won at a conference': 'w=begin(GER,FRA) take(GER,78,36) aim(GER,"WEST") w=peace(GER,FRA) w.points[GER]=60 eq(votes(GER,w,"78:36",0),0) for i=1,3 do War.Vote(S,world,GER,w.id,"78:36",true) end turn() eq(done(GER,"WEST"),true) eq(find("PAY",{to=GER}).amount,300)',
 'a city that is only kept is not won': 'w=begin(GER,FRA) take(GER,78,36) aim(GER,"WEST") w=peace(GER,FRA) turn() eq(at(78,36).p,GER) eq(done(GER,"WEST"),false)',
 'once America has joined that is over, and can be swapped at once': 'aim(GER,"WEST") begin(USA,GER,true) eq(War.AmbitionProgress(S,world,GER).possible,false) eq(War.CanSwap(S,world,GER),true) S.wars={} turn() eq(keys(GER),"HISTORIC TWO FIFTEEN") eq(aim(GER,"TWO"),true)',
 'two cities at one conference': 'w=begin(GER,FRA) take(GER,78,36) take(GER,69,23) set(GER,"TWO") w=peace(GER,FRA) w.points[GER]=100 for _,k in ipairs({"78:36","69:23"}) do War.Vote(S,world,GER,w.id,k,true) War.Vote(S,world,GER,w.id,k,true) end turn() eq(done(GER,"TWO"),true) eq(War.AmbitionPoints(S,GER),10)',
 'a lost vote spoils it, a teammate\'s does not': 'for i=1,2 do fresh("ambition") for _,c in ipairs({{78,36},{69,23}}) do at(c[1],c[2]).p=FRA end begin(GER,FRA) take(GER,78,36) take(GER,69,23) set(GER,"TWO") w=peace(GER,FRA) w.points[GER]=100 w.points[ITA]=100 w.points[FRA]=100 for _,k in ipairs({"78:36","69:23"}) do War.Vote(S,world,GER,w.id,k,true) War.Vote(S,world,GER,w.id,k,true) end War.Vote(S,world,i==1 and GER or ITA,w.id,"GOLD1",true) War.Vote(S,world,FRA,w.id,"GOLD1",true) turn() eq(done(GER,"TWO"),i==2) end',
 'voting in vain against the other side spoils it as well': 'begin(GER,FRA) take(GER,78,36) take(GER,69,23) set(GER,"TWO") w=peace(GER,FRA) w.points[GER]=100 w.points[FRA]=100 for _,k in ipairs({"78:36","69:23"}) do War.Vote(S,world,GER,w.id,k,true) War.Vote(S,world,GER,w.id,k,true) end War.Vote(S,world,GER,w.id,"GOLD2",true) for i=1,2 do War.Vote(S,world,FRA,w.id,"GOLD2",true) end turn() eq(done(GER,"TWO"),false)',
 'one city each is not two for anybody': 'begin(GER,FRA) take(GER,78,36) take(ITA,69,23) aim(GER,"TWO") aim(ITA,"TWO") w=peace(GER,FRA) w.points[GER]=100 for _,k in ipairs({"78:36","69:23"}) do War.Vote(S,world,GER,w.id,k,true) War.Vote(S,world,GER,w.id,k,true) end turn() eq(find("RESULT",{key="69:23"}).result,"WON") eq(done(GER,"TWO"),false) eq(done(ITA,"TWO"),false)',
 'a city through a crisis, only for the one who got it': 'only("ambition","crisis") set(GER,"CRISIS") set(ITA,"CRISIS") run({{act="CEDE",x=101,y=46,from=POL,to=GER}}) eq(War.CanSwap(S,world,GER),false) turn() eq(done(GER,"CRISIS"),true) eq(done(ITA,"CRISIS"),false) eq(GOLD[GER],450) eq(War.AmbitionPoints(S,GER),0)',
 'a city lost in a peace and got back': 'begin(GER,FRA) take(GER,78,36) eq(keys(FRA),"HISTORIC TWO FIFTEEN") w=peace(GER,FRA) turn() eq(at(78,36).p,GER) turn() eq(keys(FRA),"HISTORIC TWO BACK") aim(FRA,"BACK") begin(FRA,GER) take(FRA,78,36) turn(3) eq(done(FRA,"BACK"),false) w=peace(FRA,GER) turn(2) eq(at(78,36).p,FRA) eq(done(FRA,"BACK"),true) eq(GOLD[FRA],450) turn() eq(S.ambition.lost["78:36"][FRA],nil)',
 'retaken but given back again is not got back': 'begin(GER,FRA) take(GER,78,36) peace(GER,FRA) turn(2) aim(FRA,"BACK") begin(FRA,GER) take(FRA,78,36) w=peace(FRA,GER) War.Keep(S,world,FRA,w.id,"78:36",false) turn(3) eq(at(78,36).p,GER) eq(done(FRA,"BACK"),false) eq(key(FRA),"BACK")',
 'a lost city that a teammate gets back is back, and handing it over later gives nothing': 'only("ambition","crisis") run({{act="CEDE",x=86,y=40,from=ITA,to=AUS}}) turn() assert(S.ambition.lost["86:40"]) at(86,40).p=GER turn() eq(S.ambition.lost["86:40"],nil) set(ITA,"BACK") at(86,40).p=ITA turn(3) eq(done(ITA,"BACK"),false)',
 'a lost city that is destroyed makes it impossible': 'only("ambition","crisis") run({{act="CEDE",x=86,y=40,from=ITA,to=AUS}}) turn() set(ITA,"BACK") for i,c in ipairs(C) do if c.x==86 and c.y==40 then table.remove(C,i) break end end turn() eq(War.CanSwap(S,world,ITA),true) eq(key(ITA),"BACK")',
 'protection: the attacked country keeps its city': 'for i=1,3 do fresh("ambition","crisis") at(101,46).p=POL at(92,37).p=AUS set(BRI,"PROTECT") set(FRA,"PROTECT") run({{act="CEDE",x=92,y=37,from=AUS,to=ITA}}) turn() begin(GER,POL) if i==1 then take(GER,101,46) end begin(BRI,GER,true) turn(2) if i==2 then T=T+40 end w=peace(GER,POL) turn(2) eq(done(BRI,"PROTECT"),i>1) eq(done(FRA,"PROTECT"),false) end',
 'no protection without a crisis before': 'only("ambition","crisis") set(BRI,"PROTECT") begin(GER,POL) begin(BRI,GER,true) peace(GER,POL) turn(2) eq(done(BRI,"PROTECT"),false)',
 'the crisis part may say who protected somebody': 'only("ambition","crisis") set(BRI,"PROTECT") local r=T War.KeptSafe=function(s,p,since) return p==BRI and r>=since end turn(2) eq(done(BRI,"PROTECT"),false) r=T turn() eq(done(BRI,"PROTECT"),true) set(FRA,"PROTECT") War.ProtectorKept=function(s,w,p) return p==FRA end turn() eq(done(FRA,"PROTECT"),true)',
 '15 units in one war, counted from the choice': 'begin(SPA,FRA) begin(SPA,POL) kill(SPA,FRA,5) aim(SPA,"FIFTEEN") kill(SPA,FRA,14) kill(SPA,POL,14) kill(FRA,SPA,3) eq(have(SPA),14) turn() eq(done(SPA,"FIFTEEN"),false) kill(SPA,POL) eq(have(SPA),15) eq(select(2,War.CanSwap(S,world,SPA)),"REACHED") turn() eq(done(SPA,"FIFTEEN"),true) eq(GOLD[SPA],450)',
 'units a teammate destroyed do not count': 'begin(GER,FRA) set(GER,"FIFTEEN") set(ITA,"FIFTEEN") kill(GER,FRA,10) kill(ITA,FRA,15) turn() eq(done(ITA,"FIFTEEN"),true) eq(done(GER,"FIFTEEN"),false) eq(have(GER),10)',
 'units of a war that is over are gone': 'begin(SPA,FRA) aim(SPA,"FIFTEEN") kill(SPA,FRA,14) S.wars={} turn() eq(have(SPA),0) begin(SPA,FRA) kill(SPA,FRA) eq(have(SPA),1)',
 'a teammate sees it, an enemy does not, and a computer\'s is shown to its enemy': 'eq(War.SeesAmbition(S,world,GER,ITA),true) begin(GER,FRA) eq(War.SeesAmbition(S,world,GER,FRA),false) HUM[FRA]=false eq(War.SeesAmbition(S,world,ITA,FRA),true) eq(War.SeesAmbition(S,world,POL,FRA),false)',
 'a choice is not in the news': 'n=War.Pack(S.news or {}) aim(GER,"WEST") turn(3) eq(War.Pack(S.news or {}),n)',
 'a destroyed country gets nothing': 'begin(SPA,FRA) aim(SPA,"FIFTEEN") kill(SPA,FRA,15) DEAD[SPA]=true turn(2) eq(count("PAY"),0) eq(key(SPA),nil) eq(keys(SPA),"") eq(War.CanSwap(S,world,SPA),false)',
 'computers choose, and it steers goals and votes': 'for p=2,LAST do HUM[p]=false end turn() eq(key(POL)~=nil,true) eq(key(RUS),"HISTORIC") eq(key(GER),nil) w=begin(RUS,POL) eq(w.goals[1].x,101) eq(w.goals[1].y,46) eq(War.Change("vote",2,S,world,RUS,{kind="CITY",x=101,y=46,key="101:46"}),5) HUM[RUS]=true eq(War.Change("want",20,S,world,RUS,POL,101,46),20)',
 'a computer changes an ambition that became impossible': 'HUM[GER]=false set(GER,"WEST") begin(USA,GER,true) turn() eq(key(GER),"HISTORIC")',
}
off = {
 'off: nothing runs, and the screen can still ask': 'S=War.New() turn() begin(GER,FRA) S.fat[FRA]=80 turn(5) t=War.Pack(S) eq(measure(FRA,"PUSH"),false) eq(aim(FRA,"TWO"),false) eq(War.Strong(S,FRA),false) eq(War.Measure(S,FRA).kind,nil) eq(War.Ambition(S,FRA),nil) eq(#War.AmbitionOffers(S,world,FRA),0) eq(War.AmbitionProgress(S,world,FRA),nil) eq(War.CanSwap(S,world,FRA),false) eq(War.SeesAmbition(S,world,FRA,FRA),false) eq(War.Pack(S),t) eq(S.home,nil) eq(S.ambition,nil)',
 'only the home front': 'fresh("home") begin(GER,FRA) S.fat[FRA]=30 eq(measure(FRA,"PUSH"),true) eq(aim(FRA,"TWO"),false) turn(12) eq(S.ambition,nil)',
 'only ambitions': 'fresh("ambition") begin(GER,FRA) S.fat[FRA]=30 eq(measure(FRA,"PUSH"),false) eq(aim(FRA,"TWO"),true) turn(12) eq(S.home,nil)',
}
# A made-up game: everybody clicks anything, wars start, cities fall, countries die. The dice are only in here.
GAME = r'''
local seed=SEED local function dice(n) seed=(seed*16807)%2147483647 return math.floor(seed/7)%n end
S=War.New() if PARTS then only(unpack(PARTS)) end ACTS={} GOLD={} for p=0,LAST do GOLD[p]=dice(400) HUM[p]=dice(3)==0 end if dice(3)==0 then TEAM[BRI]=TEAM[FRA] end if dice(4)==0 then TEAM[ITA]=33 end
local points,charged,used={}, {}, {}
local earn=War.Earn War.Earn=function(w,p,n) points[p]=(points[p] or 0)+n earn(w,p,n) end      -- only the ambitions' own points pass through here
local tell=War.Tell War.Tell=function(s,n) if n.result=="AMBITION" then assert(War.AmbitionsDone(s,n.by)[n.key],"news before it is done") end if n.result=="RATION" or n.result=="PUSH" or n.result=="SEEK" then local k=n.by..n.result assert(not used[k],"a measure twice in one war period: "..k) used[k]=true end tell(s,n) end
local start=War.Begin War.Begin=function(s,world,a,b,joined,helped) if joined then assert(War.MayDeclare(s,world,a),"joined in spite of its promise") end
 for _,p in ipairs(world.Majors()) do local n=0 for _,w in ipairs(s.wars) do if War.Side(w,world,p) then n=n+1 end end if n==0 then for _,k in ipairs({"RATION","PUSH","SEEK"}) do used[p..k]=nil end end end
 return start(s,world,a,b,joined,helped) end
local function any() local m=world.Majors() return m[dice(#m)+1] end
local KIND={"RATION","PUSH","PEACE","NONE"}
local function look()
 local t=War.Pack(S)
 for p=0,LAST do for _,k in ipairs(KIND) do War.CanMeasure(S,world,p,k) end War.Strong(S,p) War.Measure(S,p).used.X=true War.Ambition(S,p) War.AmbitionPoints(S,p) War.AmbitionsDone(S,p).X=1
  War.AmbitionOffers(S,world,p) War.CanSwap(S,world,p) War.SeesAmbition(S,world,0,p) local g=War.AmbitionProgress(S,world,p) if g then assert(g.have<=g.need and g.have>=0) end end
 assert(War.Pack(S)==t,"looking changed the state")
end
PAID={} local seen=0
local function fair()
 for n=seen+1,#ACTS do local a=ACTS[n] if a.act=="PAY" then PAID[a.to]=(PAID[a.to] or 0)+a.amount end end seen=#ACTS
 for p=0,LAST do
  local f=S.fat[p] or 0 assert(f>=0 and f<=100 and f==math.floor(f)) assert(GOLD[p]>=0,"gold below 0")
  local gold,big=0,0 for k in pairs(War.AmbitionsDone(S,p)) do for _,a in ipairs(War.AMBITIONS) do if a.key==k then gold=gold+(a.big and 300 or 150) big=big+(a.big and 10 or 0) end end end
  local paid=PAID[p] or 0
  if not PARTS or #PARTS<4 then assert(paid==gold,"paid "..paid.." for "..gold) assert((points[p] or 0)==big-War.AmbitionPoints(S,p),"points for the next war") end
  local h=S.home and S.home[p] if h then assert(not h.kind or h.till>T or DEAD[p],"a measure without end") end
 end
end
for t=1,70 do
 for i=1,3+dice(4) do
  local a,b,w=any(),any(),S.wars[dice(#S.wars+1)+1]
  local d=dice(22)
  if d<2 and TEAM[a]~=TEAM[b] and not War.Between(S,world,a,b) and #S.wars<5 then begin(a,b,d==1 and War.MayDeclare(S,world,a))
  elseif d<6 then local k=KIND[dice(4)+1] cmd(a,{Do="MEASURE",Kind=k}) if dice(2)==0 then cmd(a,{Do="MEASURE",Kind=k}) end
  elseif d<9 then local o=War.AmbitionOffers(S,world,a) local k=o[dice(3)+1] k=k and k.key or "ALGIERS" cmd(a,{Do="AMBITION",Key=k}) if dice(2)==0 then cmd(a,{Do="AMBITION",Key=k}) end
  elseif d==9 and dice(12)==0 and #world.Majors()>4 then for _,c in ipairs(C) do if c.p==a then c.p=b end end DEAD[a]=true
  elseif d==10 and dice(4)==0 then local c=world.Cities(a)[1] if c then at(c.x,c.y).p=War.Members(world,TEAM[a])[1] end      -- handed to a teammate
  elseif d==11 and dice(4)==0 and TEAM[a]~=TEAM[b] and S.on and not War.Between(S,world,a,b) then local c=world.Cities(a) if #c>1 then run({{act="CEDE",x=c[2].x,y=c[2].y,from=a,to=b}}) end
  elseif w then
   local x,y=War.Members(world,w.teams[1]) y=War.Members(world,w.teams[2]) x,y=x[dice(#x)+1],y[dice(#y)+1]
   if x and y then if dice(2)==0 then x,y=y,x end
    if d<16 then kill(x,y,dice(6)+1) elseif d<18 then local c=world.Cities(y) c=c[dice(#c)+1] if c then take(x,c.x,c.y) end
    elseif d<20 then if dice(2)==0 then War.Ask(S,world,x,w.id,dice(2)==0) else War.Answer(S,world,x,w.id,dice(2)==0) end
    elseif w.conference then for n=1,6 do local q=w.conference.demands[dice(#w.conference.demands)+1] if q then War.Vote(S,world,dice(2)==0 and x or y,w.id,q.key,true) end end end end
  end
 end
 for _,p in ipairs(world.Majors()) do local n=0 for _,w in ipairs(S.wars) do if War.Side(w,world,p) then n=n+1 end end if n==0 then for _,k in ipairs({"RATION","PUSH","SEEK"}) do used[p..k]=nil end end end
 if dice(9)==0 then GOLD[any()]=dice(30) end
 turn() if t%4==0 then look() end fair()
end
local n=0 for p=0,LAST do for _ in pairs(War.AmbitionsDone(S,p)) do n=n+1 end end
return n.."|"..count("CHARGE").."|"..War.Pack(S)
'''
SETS = ['{"home","ambition"}', '{"home"}', '{"ambition"}', '{"home","ambition","crisis"}']
game = lambda seed, parts: ('SEED=%d PARTS=%s' % (seed, parts), GAME)
def games(name, jobs, twice):
    first = pretend.many(jobs); bad = [(j[0], e) for j, (e, _) in zip(jobs, first) if e]
    if not bad and twice: bad = [(j[0], 'the second time was different') for j, a, b in zip(jobs, first, pretend.many(jobs)) if a != b]
    if not bad:
        t = [o.split('|')[:2] for _, o in first]
        name += ' (%d ambitions reached, %d payments)' % (sum(int(a) for a, _ in t), sum(int(b) for _, b in t))
    print('FAIL ' if bad else 'ok   ', name, *bad[:3])
    return bool(bad)
start = time.time()
tests = {}
for group, parts in ((home, '"home"'), (ambition, '"ambition"'), (off, '"home","ambition"')):
    for name, code in group.items(): tests[name] = 'fresh(%s) %s' % (parts, code)
bad = pretend.report(tests)
bad += games('200 made-up games, each played twice with the same result', [game(1000 + n, SETS[n % 4]) for n in range(200)], True)
# With everything off a game is the same as without this file.
script = 'S=War.New() for p=2,LAST do HUM[p]=false end begin(GER,FRA) turn(4) take(GER,78,36) kill(GER,FRA,9) turn(20) begin(ITA,POL) turn(30) return War.Pack(S)'
runs = []
for rules in (ALONE, WITHOUT): pretend.RULES = rules; runs.append(pretend.run(script))
same = runs[0] == runs[1] and runs[0][0] is None and runs[0][1] != ''; bad += not same
print('ok   ' if same else 'FAIL ', 'with both parts off a game is the same as without them')
pretend.RULES = WITH_CRISIS
bad += games('60 made-up games together with the crisis part as it is now', [game(5000 + n, '{"crisis","home","ambition","revenge"}') for n in range(60)], False)
print('%d failed' % bad if bad else 'ALL CHECKS PASSED', 'in %d seconds' % (time.time() - start))
sys.exit(1 if bad else 0)
