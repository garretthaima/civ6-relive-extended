"""python -I war/tools/tension.py <64-bit lua51.dll>: how world tension grows under the real rules, in a few wars written down here. Prints one table; nothing is random."""
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pretend
# What happens on which turn after the start. Whoever joins really is at war then, but takes no city.
PLAN = {
    'one attack, no city taken': '[1]="attack(GER,POL)"',
    'one war, Poland falls (2 cities)': '[1]="attack(GER,POL)",[8]="take(GER,101,46)",[15]="take(GER,104,50)"',
    'two fronts, 5 cities': '[1]="attack(GER,POL)",[8]="take(GER,101,46)",[15]="take(GER,104,50)",[20]="attack(GER,FRA)",[28]="take(GER,69,23)",[35]="take(GER,78,36)",[42]="take(GER,79,48)"',
    'the same, 3 cities given back on turn 45': '[1]="attack(GER,POL)",[8]="take(GER,101,46)",[15]="take(GER,104,50)",[20]="attack(GER,FRA)",[28]="take(GER,69,23)",[35]="take(GER,78,36)",[42]="take(GER,79,48)",[45]="at(69,23).p=FRA at(78,36).p=FRA at(79,48).p=FRA"',
    'Germany 2 wars, Italy 1, 6 cities': '[1]="attack(GER,POL)",[8]="take(GER,101,46)",[10]="attack(ITA,AUS)",[15]="take(GER,104,50)",[18]="take(ITA,92,37)",[25]="attack(GER,NOR)",[30]="take(ITA,95,42)",[35]="take(GER,87,70)",[42]="take(GER,92,69)"',
    'a large aggressor: 4 wars, 9 cities': '[1]="attack(GER,POL)",[6]="take(GER,101,46)",[10]="take(GER,104,50)",[12]="attack(GER,NOR)",[16]="take(GER,87,70)",[20]="take(GER,92,69) attack(GER,AUS)",[26]="take(GER,92,37)",[30]="take(GER,100,40)",[34]="take(GER,95,42)",[36]="attack(GER,FRA)",[44]="take(GER,69,23)",[50]="take(GER,78,36)"',
    'Russia instead: 2 wars, 4 cities': '[1]="attack(RUS,FIN)",[8]="take(RUS,107,78)",[14]="take(RUS,106,71)",[18]="attack(RUS,OTT)",[28]="take(RUS,111,21)",[36]="take(RUS,114,28)"',
}
CODE = '''only() local first=T local plan={%s} function attack(a,b) if not War.Between(S,world,a,b) then begin(a,b) end end local out,when={},{}
for i=1,60 do turn() if plan[i] then assert(loadstring(plan[i]))() end if i%%10==0 then out[#out+1]=War.Tension(S) end end
local seen={} for _,a in ipairs(ACTS) do if a.act=="JOIN" and not seen[a.by] then seen[a.by]=true when[#when+1]=NAMES[a.by]:gsub("RWW_","").." "..(a.t-first) end end
return table.concat(out,",").."|"..(S.threat and NAMES[S.threat] or "none").."|"..table.concat(when,", ")'''
bad = 0
print('%-42s' % 'tension on turn' + ''.join('%4d' % t for t in range(10, 61, 10)) + '  main threat; who joins on which turn')
for (name, _), (err, text) in zip(PLAN.items(), pretend.many([(CODE % p,) for p in PLAN.values()])):
    if err: bad += 1; print('FAIL', name, err); continue
    numbers, threat, joins = text.split('|')
    print('%-42s' % name + ''.join('%4s' % n for n in numbers.split(',')) + '  %s; %s' % (threat.title(), joins.title() or 'nobody'))
sys.exit(bad)
