"""python -I tools/check_leanings.py <DebugGameplay copy> <DebugConfiguration copy>: runs our SQL on in-memory copies and lists what each country gets."""
import sqlite3, sys, os, xml.dom.minidom as X, re
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ReliveAtlantic'); bad = []
def mem(p):
    s = sqlite3.connect(f'file:{p}?mode=ro', uri=True); c = sqlite3.connect(':memory:', isolation_level=None); s.backup(c); return c
c = mem(sys.argv[1]); q = lambda s, *a: c.execute(s, a).fetchall()
if q("select 1 from Modifiers where ModifierId like 'RATL_%'"): sys.exit('this database already has our bonuses: use one from a game without them')
fk = set(q('pragma foreign_key_check')); c.execute('pragma foreign_keys=on'); c.create_function('Make_Hash', 1, lambda t: hash(t) & 0x7fffffff)
wish = lambda: set(q("""select t.LeaderType, i.Item, i.Value, l.ListType from AiLists l join AiFavoredItems i using(ListType) join LeaderTraits t on t.TraitType=l.LeaderType where l.System='UnitPromotionClasses'
    union select h.LeaderType, i.Item, i.Value, l.ListType from AiLists l join AiFavoredItems i using(ListType) join AgendaTraits a on a.TraitType=l.AgendaType join HistoricalAgendas h on h.AgendaType=a.AgendaType where l.System='UnitPromotionClasses'
    union select n.LeaderType, i.Item, i.Value, l.ListType from AiLists l join AiFavoredItems i using(ListType) join CivilizationTraits t on t.TraitType=l.LeaderType join CivilizationLeaders n using(CivilizationType) where l.System='UnitPromotionClasses'"""))
wish0 = wish()
c.executescript(open(here+'/Data/Leanings.sql', encoding='utf-8').read()); c.executescript(open(here+'/Data/Rivals.sql', encoding='utf-8').read())
# Russia's infantry: every infantry unit it can build, nothing else, for both countries and all their leaders
rus = {u for u, in q("select substr(ModifierId,10) from TraitModifiers where TraitType='TRAIT_CIVILIZATION_MOTHER_RUSSIA' and ModifierId like 'RATL_RUS_UNIT_%'")}
ussr = {u for u, in q("select substr(ModifierId,10) from TraitModifiers where TraitType='TRAIT_CIVILIZATION_RWW_COMMUNIST_NATIONALISM' and ModifierId like 'RATL_RUS_UNIT_%'")}
print('Russian infantry:', len(rus), sorted(u[5:] for u in rus))
if rus != ussr or {p for u in rus for p, in q('select PromotionClass from Units where UnitType=?', u)} != {'PROMOTION_CLASS_INFANTRY'}: bad.append(('Russian infantry', rus ^ ussr))
if not {'UNIT_RWW_RIFLEMAN', 'UNIT_CONSCRIPT', 'UNIT_GW_INFANTRY', 'UNIT_RWW_INFANTRY', 'UNIT_RED', 'UNIT_JFD_PREOBRAZHENSKY'} <= rus: bad.append('Russian infantry incomplete')
if {v for v, in q("select Value from ModifierArguments where Name='Amount' and ModifierId like 'RATL_RUS_UNIT_%'")} not in ({50}, {'50'}): bad.append('Russian infantry amount')
if {l for l, in q("select LeaderType from LeaderTraits where TraitType='TRAIT_RATL_INFANTRY'")} != {'LEADER_JFD_NICHOLAS_II', 'LEADER_JFD_LENIN', 'LEADER_JFD_STALIN'}: bad.append('Russian leaders')
# Britain's big ships: who wants them, and the iron and oil from its dockyards
BB, HC = 'PROMOTION_CLASS_BATTLESHIP', 'PROMOTION_CLASS_HEAVY_CRUISER'; G5, WC, LG = 'LEADER_GEORGE_V', 'LEADER_JFD_CHURCHILL', 'LEADER_DLG'
new = {x[:3] for x in wish()-wish0 if not x[3].startswith('RATL_Rus')}; print('new ship wishes:', sorted(new))
if new != {(G5, BB, 75), (WC, BB, 75), (G5, HC, 25), (WC, HC, 25), (LG, HC, 25)} or wish0-wish(): bad.append(('British ship wishes', new, wish0-wish()))
total = {(l, i): sum(v for a, b, v, _ in wish() if (a, b) == (l, i)) for l in (G5, WC, LG) for i in (BB, HC)}; print('in total with Relive:', total)
if total != {(G5, BB): 75, (WC, BB): 75, (LG, BB): 50, (G5, HC): 25, (WC, HC): 25, (LG, HC): 25}: bad.append(('Relive has changed its British ship wishes', total))
if {l for l, in q("select LeaderType from CivilizationLeaders where CivilizationType='CIVILIZATION_ENGLAND'")} != {G5, WC, LG}: bad.append('British leaders')
free = set(q("""select t.TraitType, m.ModifierType, m.OwnerRequirementSetId, m.SubjectRequirementSetId, i.ModifierType, r.Value, n.Value from TraitModifiers t join Modifiers m using(ModifierId)
    join ModifierArguments a on a.ModifierId=m.ModifierId and a.Name='ModifierId' join Modifiers i on i.ModifierId=a.Value join ModifierArguments r on r.ModifierId=i.ModifierId and r.Name='ResourceType'
    join ModifierArguments n on n.ModifierId=i.ModifierId and n.Name='Amount' where m.ModifierId like 'RATL_%'""")); print('dockyard resources:', sorted(free))
if {x[:6]+(int(x[6]),) for x in free} != {('TRAIT_LEADER_PAX_BRITANNICA', 'MODIFIER_PLAYER_CITIES_ATTACH_MODIFIER', 'PLAYER_IS_AI', 'RATL_CITY_HAS_DOCKYARD', 'MODIFIER_SINGLE_CITY_ADJUST_FREE_RESOURCE_EXTRACTION', r, 1) for r in ('RESOURCE_IRON', 'RESOURCE_COAL', 'RESOURCE_OIL')}: bad.append(('dockyard resources', free))
if len(q("select 1 from ModifierArguments where ModifierId like 'RATL_%' and Name='ResourceType'")) != 3: bad.append('more free resources than the three')
light = max([v for l, i, v, _ in wish() if l in (G5, WC, LG) and i == 'PROMOTION_CLASS_LIGHT_CRUISER'] or [0]); print('strongest British wish for light cruisers:', light)
if light >= 75: bad.append('light cruisers wanted as much as battleships')
if q("select CivilizationType from CivilizationTraits where TraitType='TRAIT_LEADER_PAX_BRITANNICA'") != [('CIVILIZATION_ENGLAND',)] or q("select 1 from LeaderTraits where TraitType='TRAIT_LEADER_PAX_BRITANNICA'"): bad.append('Pax Britannica is not only British')
if q("select RequirementSetType, RequirementType, Inverse, Name, Value from RequirementSets join RequirementSetRequirements using(RequirementSetId) join Requirements using(RequirementId) join RequirementArguments using(RequirementId) where RequirementSetId='RATL_CITY_HAS_DOCKYARD'") != [('REQUIREMENTSET_TEST_ALL', 'REQUIREMENT_CITY_HAS_DISTRICT', 0, 'DistrictType', 'DISTRICT_ROYAL_NAVY_DOCKYARD')]: bad.append('dockyard condition')
if q("select RequirementType, Inverse from RequirementSetRequirements join Requirements using(RequirementId) where RequirementSetId='PLAYER_IS_AI'") != [('REQUIREMENT_PLAYER_IS_HUMAN', 1)]: bad.append(('computer player condition', q("select * from RequirementSetRequirements join Requirements using(RequirementId) where RequirementSetId='PLAYER_IS_AI'")))
if q("select MaxPerPlayer, OnePerCity from Districts where DistrictType='DISTRICT_ROYAL_NAVY_DOCKYARD'")[0][1] != 1: bad.append('several dockyards in one city')
tech = lambda t: {t} | {y for x, in q('select PrereqTech from TechnologyPrereqs where Technology=?', t) for y in tech(x)}
burn = q("select u.UnitType, u.PrereqTech from Units u join Units_XP2 x using(UnitType) where x.ResourceMaintenanceType='RESOURCE_OIL' and u.PromotionClass in (?,?) and (u.TraitType is null or u.TraitType in (select TraitType from CivilizationTraits where CivilizationType='CIVILIZATION_ENGLAND'))", BB, HC)
print('British capital ships that burn oil:', [(u[5:], t[9:], 'after Combustion' if 'TECH_RWW_COMBUSTION' in tech(t) else 'does not need Combustion') for u, t in burn])
# Ships (Navy.sql)
team = lambda: dict((a, (n, x, p)) for a, n, x, p in q("select AiType,MinNumber,MaxNumber,MinPercentage from OpTeamRequirements where TeamName='Naval Superiority Force'")); others_t = lambda: q("select * from OpTeamRequirements where TeamName<>'Naval Superiority Force' order by 1,2")
b4, o4 = team(), others_t()
if b4['UNITTYPE_NAVAL'][2] <= 1: bad.append(('Relive has changed its sea patrol, look at Navy.sql again', b4))
c.executescript(open(here+'/Data/Navy.sql', encoding='utf-8').read()); t4 = team(); print('sea patrol before:', b4, 'after:', t4)
if t4['UNITTYPE_NAVAL'] != (3, None, 1) or t4['UNITTYPE_MELEE'][0] or t4['UNITTYPE_RANGED'][0] or t4['UNITTYPE_LAND_COMBAT'][1] != 0 or o4 != others_t(): bad.append('sea patrol')
iron = q("select distinct u.PromotionClass from Units u join UnitAiInfos a on a.UnitType=u.UnitType and a.AiType='UNITTYPE_NAVAL' where u.TraitType is null and u.StrategicResource is null and u.Combat>0")
print('patrol ships without iron:', [x[0][16:] for x in iron])
land = {x for x, in q("select UnitType from UnitAiInfos where AiType='UNITTYPE_LAND_COMBAT'")}; sea = {x for x, in q("select UnitType from Units where Domain='DOMAIN_SEA'")}
fight = q("select distinct u.UnitType from Units u join UnitAiInfos a using(UnitType) where u.Domain='DOMAIN_LAND' and u.Combat>0 and a.AiType in ('UNITTYPE_MELEE','UNITTYPE_RANGED','UNITAI_COMBAT')"); loose = [x for x, in fight if x not in land]
print('land fighters:', len(fight), 'not marked as such by Relive:', loose)
if land & sea: bad.append(('ships marked as land units', land & sea))
if len(iron) < 3: bad.append(('too few ships without iron for the patrol', iron))
navy = {x for x, in q("select distinct CivilizationType from CivilizationLeaders join LeaderTraits using(LeaderType) where TraitType='TRAIT_RATL_NAVY'")}; print('more ships:', sorted(x[13:] for x in navy))
if len(navy) != 13 or navy & {'CIVILIZATION_ENGLAND', 'CIVILIZATION_RWW_POLAND', 'CIVILIZATION_ROME', 'CIVILIZATION_NORWAY'}: bad.append('navy countries')
if q("select OwnerRequirementSetId from Modifiers where ModifierId='RATL_NAVY_SHIPS'") != [('PLAYER_IS_AI',)] or not q("select 1 from RequirementSets where RequirementSetId='PLAYER_IS_AI'"): bad.append('ships for people too')
for l, i, s in q("select ListType, Item, System from AiFavoredItems join AiLists using(ListType) where ListType like 'RATL_%' and System='UnitPromotionClasses'"):
    if not q('select 1 from UnitPromotionClasses where PromotionClassType=?', i): bad.append((l, i))
if q("select 1 from AiLists where ListType like 'RATL_%' and LeaderType not in (select TraitType from LeaderTraits union select TraitType from CivilizationTraits)"): bad.append('a list nobody has')
# Wonders and costs (History.sql)
old = dict(q("select TechnologyType,Cost from Technologies where EraType='ERA_CLASSICAL'")); others = q("select TechnologyType,Cost from Technologies where EraType<>'ERA_CLASSICAL'")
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
for l, i in q("select ListType, Item from AiFavoredItems join AiLists using(ListType) where ListType like 'RATL_%' and System='PseudoYields'"):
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
if len(cids) != 4 or any(('Game', i) not in [x[2:] for x in P] for i in cids): bad.append('checkbox and criteria do not match')
tags = {r.getAttribute('Tag') for r in X.parse(here+'/Config/Text.xml').getElementsByTagName('Replace')}
need = set(re.findall(r"LOC_(?:RELIVE_ATLANTIC|RATL)_\w+", open(here+'/Config/Config.sql').read()+open(here+'/Data/Leanings.sql').read()+open(here+'/Data/Rivals.sql').read()))
if need-tags: bad.append(('missing text', need-tags))
print('PROBLEMS' if bad else 'ALL CHECKS PASSED', *bad, sep='\n')
