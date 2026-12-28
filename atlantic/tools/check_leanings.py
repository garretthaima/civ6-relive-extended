"""python -I tools/check_leanings.py <DebugGameplay copy> <DebugConfiguration copy>: runs our SQL on in-memory copies and lists what each country gets."""
import sqlite3, sys, os, xml.dom.minidom as X, re
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ReliveAtlantic'); bad = []
def mem(p):
    s = sqlite3.connect(f'file:{p}?mode=ro', uri=True); c = sqlite3.connect(':memory:', isolation_level=None); s.backup(c); return c
c = mem(sys.argv[1]); q = lambda s, *a: c.execute(s, a).fetchall()
if q("select 1 from Modifiers where ModifierId like 'RATL_%'"): sys.exit('this database already has our bonuses: use one from a game without them')
fk = set(q('pragma foreign_key_check')); c.execute('pragma foreign_keys=on')
c.executescript(open(here+'/Data/Leanings.sql', encoding='utf-8').read()); c.executescript(open(here+'/Data/Rivals.sql', encoding='utf-8').read())
# Wonders and costs (History.sql)
c.create_function('Make_Hash', 1, lambda t: hash(t) & 0x7fffffff); old = dict(q("select TechnologyType,Cost from Technologies where EraType='ERA_CLASSICAL'")); others = q("select TechnologyType,Cost from Technologies where EraType<>'ERA_CLASSICAL'")
c.executescript(open(here+'/Data/History.sql', encoding='utf-8').read())
bad += [('tech cost', t) for t, v in q("select TechnologyType,Cost from Technologies where EraType='ERA_CLASSICAL'") if abs(v-old[t]*.8) > .51]
if others != q("select TechnologyType,Cost from Technologies where EraType<>'ERA_CLASSICAL'"): bad += ['other tech costs changed']
print('wonders by owner:'); own = {}
for b, t, v in q("select b.BuildingType,b.TraitType,ct.CivilizationType from Buildings b left join CivilizationTraits ct on ct.TraitType=b.TraitType where b.IsWonder=1"): own.setdefault((v or t or 'EVERYONE').replace('CIVILIZATION_', ''), []).append(b[9:])
for k, v in own.items(): print('  ', k, ', '.join(v))
if 'EVERYONE' in own or len({b for l in own.values() for b in l}) != 17 or len(own.get('TRAIT_RATL_NOBODY', [])) != 5: bad += ['wonder locks']
if q("select 1 from LeaderTraits where TraitType like '%CONCENTRATION%' union select 1 from CivilizationTraits where TraitType like '%CONCENTRATION%'"): bad += ['camp district']
bad += [('foreign key', x) for x in set(q('pragma foreign_key_check'))-fk]
for m, t in q("select ModifierId, ModifierType from Modifiers where ModifierId like 'RATL_%'"):
    a = {x for x, in q('select Name from ModifierArguments where ModifierId=?', m)}
    like = [set(x.split(',')) for x, in q("select group_concat(Name) from Modifiers join ModifierArguments using(ModifierId) where ModifierType=? and ModifierId not like 'RATL_%' group by ModifierId", t)]
    if a not in like: bad.append(('arguments unlike any in the game', m, a))
    linked = q("select 1 from TraitModifiers where ModifierId=?", m) or q("select 1 from ModifierArguments where Name='ModifierId' and Value=?", m)
    if not linked: bad.append(('not linked', m))
col = {'UnitType': 'Units', 'ModifierId': 'Modifiers'}
for m, n, v in q("select ModifierId, Name, Value from ModifierArguments where ModifierId like 'RATL_%'"):
    if n in col and not q(f'select 1 from {col[n]} where {n}=?', v): bad.append((m, n, v))
for l, i in q("select ListType, Item from AiFavoredItems where ListType like 'RATL_%'"):
    if not q('select 1 from PseudoYields where PseudoYieldType=?', i): bad.append((l, i))
far = q("select ListType, Value from AiFavoredItems where Item='Foreign Continent' and ListType in ('Churchill_Settle','DLG_Settle','George_V_Settle','DeGaulle_Settle','Wilhelmina_Settle')")
if len(far) != 5 or any(v for _, v in far): bad.append(('far settling', far))
print('per country:', q("select CivilizationType, count(*) from TraitModifiers join CivilizationTraits using(TraitType) where ModifierId like 'RATL_%' group by 1"))
g = q("select u.UnitType, u.PromotionClass, a.Value from ModifierArguments a join Units u on 'RATL_GER_'||u.UnitType=a.ModifierId where a.Name='Amount'")
print('Germany:', len(g), 'unit types;', [x[0] for x in g if x[2] in (50, '50')], '| classes:', sorted({(x[1] or '?').replace('PROMOTION_CLASS_', '') for x in g}))
k = mem(sys.argv[2])
if not k.execute("select 1 from Parameters where Key2='PlayEuropeAgain.lua'").fetchone(): bad.append('config copy has no YnAMP')
k.executescript(open(here+'/Config/Config.sql', encoding='utf-8').read())
P = k.execute("select ParameterId, DefaultValue, ConfigurationGroup, ConfigurationId from Parameters where ParameterId like 'ReliveAtlantic%' and Domain='bool'").fetchall(); print('checkboxes:', P)
# City-states: the game keeps exactly those the setup list shows, nothing hangs in the air, and no country is touched
levels = "select CivilizationType from Civilizations where StartingCivilizationLevelType%s'CIVILIZATION_LEVEL_CITY_STATE' order by 1"
before = q(levels % '<>'); fk = set(q('pragma foreign_key_check')); leaders = {x for x, in q("select LeaderType from CivilizationLeaders join Civilizations using(CivilizationType) where StartingCivilizationLevelType<>'CIVILIZATION_LEVEL_CITY_STATE'")}
c.executescript(open(here+'/Data/CityStates.sql', encoding='utf-8').read())
left = {x for x, in q(levels % '=')}; shown = {x for x, in k.execute("select Value from MapSupportedValues where Map='ReliveAtlantic.lua' and Domain='Expansion2CityStates'")}
have = {x for x, in q("select LeaderType from CivilizationLeaders")}; led = {x for x, in q("select CivilizationType from CivilizationLeaders")}
print('city-states:', len(left), 'in the game,', len(shown), 'in the setup list')
if len(left) != 34 or left != shown: bad.append(('city-state lists differ', left ^ shown))
if before != q(levels % '<>') or not leaders <= have or not left <= led: bad.append('a country or leader went missing with the city-states')
bad += [('foreign key after city-states', x) for x in set(q('pragma foreign_key_check'))-fk]
mod = X.parse(here+'/ReliveAtlantic.modinfo'); txt = lambda e: e.firstChild.data
files = {txt(f) for f in mod.getElementsByTagName('Files')[-1].getElementsByTagName('File')}; used = {txt(f) for f in mod.getElementsByTagName('File')}
disk = {os.path.relpath(os.path.join(d, f), here).replace('\\', '/') for d, _, fs in os.walk(here) for f in fs if not f.endswith('.modinfo')}
if not files == used == disk: bad.append(('files', files ^ used, files ^ disk))
# The calendar (Calendar.sql and Config.sql)
c.executescript(open(here+'/Data/Calendar.sql', encoding='utf-8').read())
if q("select Year from StartEras where EraType='ERA_CLASSICAL'") != [(1911,)] or q("select count(*), min(TurnsPerIncrement), max(TurnsPerIncrement) from GameSpeed_Turns") != [(len(q("select 1 from GameSpeeds")), 291, 291)]: bad.append('calendar years or turns')
if k.execute("select Value from DomainValues join MapDomainOverrides using (Domain) where ParameterId='GameCalendar' and Map='ReliveAtlantic.lua'").fetchall() != [('CALENDAR_STANDARD_FROM_START_ERA',)]: bad.append('calendar choice')
cids = [txt(e) for e in mod.getElementsByTagName('ConfigurationId')]
if len(cids) != 3 or any(('Game', i) not in [x[2:] for x in P] for i in cids): bad.append('checkbox and criteria do not match')
tags = {r.getAttribute('Tag') for r in X.parse(here+'/Config/Text.xml').getElementsByTagName('Replace')}
need = set(re.findall(r"LOC_(?:RELIVE_ATLANTIC|RATL)_\w+", open(here+'/Config/Config.sql').read()+open(here+'/Data/Leanings.sql').read()+open(here+'/Data/Rivals.sql').read()))
if need-tags: bad.append(('missing text', need-tags))
print('PROBLEMS' if bad else 'ALL CHECKS PASSED', *bad, sep='\n')
