"""python -I tools/check_leanings.py <DebugGameplay copy> <DebugConfiguration copy>: runs our SQL on in-memory copies and lists what each country gets."""
import sqlite3, sys, os, json, xml.dom.minidom as X, re
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ReliveAtlantic'); bad = []
def mem(p):
    s = sqlite3.connect(f'file:{p}?mode=ro', uri=True); c = sqlite3.connect(':memory:', isolation_level=None); s.backup(c); return c
c = mem(sys.argv[1]); q = lambda s, *a: c.execute(s, a).fetchall()
if q("select 1 from Modifiers where ModifierId like 'RATL_%'"): sys.exit('this database already has our bonuses: use one from a game without them')
fk = set(q('pragma foreign_key_check')); c.execute('pragma foreign_keys=on'); c.create_function('Make_Hash', 1, lambda t: hash(t) & 0x7fffffff)
c.executescript(open(here+'/Data/Leanings.sql', encoding='utf-8').read()); c.executescript(open(here+'/Data/Rivals.sql', encoding='utf-8').read())
# Russia's infantry: every infantry unit it can build, nothing else. The USSR has the same ones, for people only
rus = {u for u, in q("select substr(ModifierId,10) from TraitModifiers where TraitType='TRAIT_CIVILIZATION_MOTHER_RUSSIA' and ModifierId like 'RATL_RUS_UNIT_%'")}
ussr = {u for u, in q("select substr(ModifierId,10) from TraitModifiers where TraitType='TRAIT_CIVILIZATION_RWW_COMMUNIST_NATIONALISM' and ModifierId like 'RATL_SOV_UNIT_%'")}
print('Russian infantry:', len(rus), sorted(u[5:] for u in rus))
if rus != ussr or {p for u in rus for p, in q('select PromotionClass from Units where UnitType=?', u)} != {'PROMOTION_CLASS_INFANTRY'}: bad.append(('Russian infantry', rus ^ ussr))
if not {'UNIT_RWW_RIFLEMAN', 'UNIT_CONSCRIPT', 'UNIT_GW_INFANTRY', 'UNIT_RWW_INFANTRY', 'UNIT_RED', 'UNIT_JFD_PREOBRAZHENSKY'} <= rus: bad.append('Russian infantry incomplete')
if {v for v, in q("select Value from ModifierArguments where Name='Amount' and (ModifierId like 'RATL_RUS_UNIT_%' or ModifierId like 'RATL_SOV_UNIT_%')")} not in ({50}, {'50'}): bad.append('Russian infantry amount')
if {l for l, in q("select LeaderType from LeaderTraits where TraitType='TRAIT_RATL_INFANTRY'")} != {'LEADER_JFD_NICHOLAS_II'}: bad.append('Russian leaders')
# The iron, coal and oil from Britain's dockyards
BB, HC = 'PROMOTION_CLASS_BATTLESHIP', 'PROMOTION_CLASS_HEAVY_CRUISER'
free = set(q("""select t.TraitType, m.ModifierType, m.OwnerRequirementSetId, m.SubjectRequirementSetId, i.ModifierType, r.Value, n.Value from TraitModifiers t join Modifiers m using(ModifierId)
    join ModifierArguments a on a.ModifierId=m.ModifierId and a.Name='ModifierId' join Modifiers i on i.ModifierId=a.Value join ModifierArguments r on r.ModifierId=i.ModifierId and r.Name='ResourceType'
    join ModifierArguments n on n.ModifierId=i.ModifierId and n.Name='Amount' where m.ModifierId like 'RATL_%'""")); print('dockyard resources:', sorted(free))
if {x[:6]+(int(x[6]),) for x in free} != {('TRAIT_LEADER_PAX_BRITANNICA', 'MODIFIER_PLAYER_CITIES_ATTACH_MODIFIER', 'PLAYER_IS_AI', 'RATL_CITY_HAS_DOCKYARD', 'MODIFIER_SINGLE_CITY_ADJUST_FREE_RESOURCE_EXTRACTION', r, 1) for r in ('RESOURCE_IRON', 'RESOURCE_COAL', 'RESOURCE_OIL')}: bad.append(('dockyard resources', free))
if len(q("select 1 from ModifierArguments where ModifierId like 'RATL_%' and Name='ResourceType'")) != 3: bad.append('more free resources than the three')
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
if t4['UNITTYPE_NAVAL'] != (3, None, 1) or t4['UNITTYPE_MELEE'][0] or t4['UNITTYPE_RANGED'][0] or t4['UNITTYPE_LAND_COMBAT'][1] != 0 or t4['UNITTYPE_CIVILIAN'][1] != 0 or o4 != others_t(): bad.append('sea patrol')
# Taking cities (Sieges.sql): exactly these rows change, and each held what Relive had when it was written
SIEGE_TABLES = ('OpTeamRequirements', 'UnitAiInfos', 'Districts_XP2', 'Buildings', 'ModifierArguments', 'PolicyModifiers', 'Units', 'Improvement_ValidBuildUnits', 'AiOperationTeams', 'Districts', 'Modifiers', 'DistrictModifiers')
snap = lambda: {t: set(q(f'select * from {t}')) for t in SIEGE_TABLES}; s0 = snap()
atk = lambda n: dict((a, (m, x, p)) for a, m, x, p in q("select AiType,MinNumber,MaxNumber,MinPercentage from OpTeamRequirements where TeamName=?", n))
a0 = atk('City Attack Force')
if (a0['UNITTYPE_ANTI_CAVALRY'][0], a0['UNITAI_COMBAT'][0], a0['UNITTYPE_SIEGE'][0], atk('City Naval Attack Force')['UNITTYPE_NAVAL'][2]) != (1, 5, 1, 20): bad.append(('Relive has changed its city attacks, look at Sieges.sql again', a0))
c.executescript(open(here+'/Data/Sieges.sql', encoding='utf-8').read()); s1 = snap(); a1 = atk('City Attack Force')
if (a1['UNITTYPE_ANTI_CAVALRY'][0], a1['UNITAI_COMBAT'][0], a1['UNITTYPE_SIEGE'][0], atk('City Naval Attack Force')['UNITTYPE_NAVAL'][2]) != (0, 4, 1, 1): bad.append(('city attacks', a1))
if [a1[x][1] for x in ('UNITTYPE_AIR', 'UNITTYPE_NAVAL', 'UNITTYPE_AIR_SIEGE')] != [0, 0, 1] or atk('Simple City Attack Force')['UNITTYPE_NAVAL'][1] != 0: bad.append(('planes or ships in the land army', a1))
if sorted(q("select OperationName,InitialStrengthAdvantage from AiOperationTeams where TeamName='City Attack Force'")) != [('Attack Walled City', 1), ('Wartime Attack Walled City', .5)]: bad.append('lead in strength')
lost, new = {t: len(s0[t]-s1[t]) for t in SIEGE_TABLES}, {t: len(s1[t]-s0[t]) for t in SIEGE_TABLES}; print('sieges, rows out and in:', lost, new)
if lost != dict(zip(SIEGE_TABLES, (7, 1, 1, 6, 2, 2, 0, 0, 2, 29, 0, 0))) or new != dict(zip(SIEGE_TABLES, (7, 6, 1, 6, 3, 0, 0, 0, 2, 29, 1, 1))): bad.append('sieges: other rows than expected')
if q("select AttackRange from Districts_XP2 where DistrictType='DISTRICT_COASTAL_DEFENSE'") != [(2,)] or q("select OuterDefenseStrength from Buildings where BuildingType='BUILDING_STAR_FORT'") != [(10,)]: bad.append('coastal guns or military base')
if q("select distinct CityStrengthModifier from Districts order by 1") != [(0,), (1,), (2,)]: bad.append('strength from districts')
if sorted(q("select substr(BuildingType,14),OuterDefenseStrength,DefenseModifier from Buildings where PrereqDistrict='DISTRICT_COASTAL_DEFENSE' and OuterDefenseStrength>0")) != [('BUNKER', 4, 4), ('COASTAL_GUN', 5, 5), ('MG_NEST', 2, 2), ('QF525', 6, 6), ('SNIPER_NEST', 2, 2)]: bad.append('buildings of the coastal guns')
if q("select DistrictType,ModifierType,Name,Value from DistrictModifiers join Modifiers using(ModifierId) join ModifierArguments using(ModifierId) where ModifierId='RATL_COASTAL_GUNS_WEAKER'") != [('DISTRICT_COASTAL_DEFENSE', 'MODIFIER_RWW_SINGLE_CITY_ADJUST_RANGED_STRIKE', 'Amount', '-10')]: bad.append('coastal gun shots')
if not q("select 1 from Improvement_ValidBuildUnits where UnitType='UNIT_MINELAYER'") or q("select 1 from UnitAiInfos where UnitType='UNIT_MINELAYER' and AiType='UNITAI_BUILD'"): bad.append('minelayers')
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
c.executescript(open(here+'/Data/Countries.sql', encoding='utf-8').read())   # after Leanings.sql and Navy.sql, as in the game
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
like = {}
for m, t in q("select ModifierId, ModifierType from Modifiers where ModifierId like 'RATL_%'"):
    a = {x for x, in q('select Name from ModifierArguments where ModifierId=?', m)}
    if t not in like: like[t] = [set(x.split(',')) for x, in q("select group_concat(Name) from Modifiers join ModifierArguments using(ModifierId) where ModifierType=? and ModifierId not like 'RATL_%' group by ModifierId", t)]
    if a not in like[t]: bad.append(('arguments unlike any in the game', m, a))
    linked = q("select 1 from TraitModifiers where ModifierId=?", m) or q("select 1 from DistrictModifiers where ModifierId=?", m) or q("select 1 from ModifierArguments where Name='ModifierId' and Value=?", m)
    if not linked: bad.append(('not linked', m))
col = {'UnitType': 'Units', 'ModifierId': 'Modifiers'}
for m, n, v in q("select ModifierId, Name, Value from ModifierArguments where ModifierId like 'RATL_%'"):
    if n in col and not q(f'select 1 from {col[n]} where {n}=?', v): bad.append((m, n, v))
for l, i in q("select ListType, Item from AiFavoredItems join AiLists using(ListType) where ListType like 'RATL_%' and System='PseudoYields'"):
    if not q('select 1 from PseudoYields where PseudoYieldType=?', i): bad.append((l, i))
far = q("select ListType, Value from AiFavoredItems where Item='Foreign Continent' and ListType in ('Churchill_Settle','DLG_Settle','George_V_Settle','DeGaulle_Settle','Wilhelmina_Settle')")
if len(far) != 5 or any(v for _, v in far): bad.append(('far settling', far))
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
eras = "select EraType, GameEraMinimumTurns, GameEraMaximumTurns from Eras_XP1 join Eras using(EraType) order by ChronologyIndex"
old = c.execute(eras).fetchall()
c.executescript(open(here+'/Data/Calendar.sql', encoding='utf-8').read())
new = c.execute(eras).fetchall(); goal = {'ERA_CLASSICAL': 70, 'ERA_MEDIEVAL': 50, 'ERA_RENAISSANCE': 35, 'ERA_INDUSTRIAL': 20}
if len(new) != 9 or any(n != ((n[0], goal[n[0]], goal[n[0]]) if n[0] in goal else o) for n, o in zip(new, old)): bad.append(('era lengths', new))
year = 1911+sum(goal.values())*2//12
if year != 1940: bad.append(('World War II begins in', year))
if q("select Year from StartEras where EraType='ERA_CLASSICAL'") != [(1911,)] or q("select count(*), min(TurnsPerIncrement), max(TurnsPerIncrement) from GameSpeed_Turns") != [(len(q("select 1 from GameSpeeds")), 291, 291)]: bad.append('calendar years or turns')
if k.execute("select Value from DomainValues join MapDomainOverrides using (Domain) where ParameterId='GameCalendar' and Map='ReliveAtlantic.lua'").fetchall() != [('CALENDAR_STANDARD_FROM_START_ERA',)]: bad.append('calendar choice')
cids = [txt(e) for e in mod.getElementsByTagName('ConfigurationId')]
if len(cids) != 4 or any(('Game', i) not in [x[2:] for x in P] for i in cids): bad.append('checkbox and criteria do not match')
tags = {r.getAttribute('Tag') for r in X.parse(here+'/Config/Text.xml').getElementsByTagName('Replace')}
need = set(re.findall(r"LOC_(?:RELIVE_ATLANTIC|RATL)_\w+", open(here+'/Config/Config.sql').read()+open(here+'/Data/Leanings.sql').read()+open(here+'/Data/Rivals.sql').read()))
if need-tags: bad.append(('missing text', need-tags))
# What twelve countries like to build (Countries.sql against tools/leanings/countries.json): added up from the tables for every leader in the game, as a
# computer and as a person, with the checkbox "Computer countries build more ships" on and off
want = json.load(open(os.path.join(here, '..', 'tools', 'leanings', 'countries.json'), encoding='utf-8')); HAND = {'PLAYER_IS_AI': False, 'PLAYER_IS_HUMAN': True, 'RATL_AI_FROM_TURN_61': False}
class Game:
    def __init__(s, *files):
        s.c = mem(sys.argv[1]); s.c.create_function('Make_Hash', 1, lambda t: hash(t) & 0x7fffffff)
        for f in files: s.c.executescript(open(f'{here}/Data/{f}.sql', encoding='utf-8').read())
        s.q = lambda x, *a: s.c.execute(x, a).fetchall()
        s.leaders = s.q("select LeaderType, CivilizationType from CivilizationLeaders join Civilizations using(CivilizationType) where StartingCivilizationLevelType='CIVILIZATION_LEVEL_FULL_CIV' order by 1")
        s.units = {u: (p, d, t, m) for u, p, d, t, m in s.q('select UnitType, PromotionClass, Domain, TraitType, MustPurchase from Units')}
        s.mods = {m: (e, o, r) for m, e, o, r in s.q('select ModifierId, EffectType, OwnerRequirementSetId, SubjectRequirementSetId from Modifiers join DynamicModifiers using(ModifierType)')}
        s.args = {}; s.by = {}
        for m, n, v in s.q("select ModifierId, Name, Value from ModifierArguments"): s.args.setdefault(m, {})[n] = v
        for t, m in s.q("select TraitType, ModifierId from TraitModifiers where ModifierId like 'RATL_%'"): s.by.setdefault(t, []).append(m)
        s.traits = {l: {t for t, in s.q('select TraitType from LeaderTraits where LeaderType=? union select TraitType from CivilizationTraits where CivilizationType=?', l, v)} for l, v in s.leaders}
        s.civ = {v: set().union(*(s.traits[l] for l, w in s.leaders if w == v)) for _, v in s.leaders}
    def speed(s, l, v, person, turn=999):   # our percentage for every unit type the country can build
        out = {u: 0 for u, (p, d, t, m) in s.units.items() if not m and (t is None or t in s.civ[v])}
        for m in [m for t in s.traits[l] for m in s.by.get(t, [])]:
            for k in (m, s.args.get(m, {}).get('ModifierId')):
                if k is None or 'PRODUCTION' not in s.mods[k][0]: continue
                own = {o for o in (s.mods[m][1], s.mods[k][1]) if o}
                if own - set(HAND) or s.mods[m][2] or s.mods[k][2]: bad.append(('unknown condition', m, k)); continue
                if any(HAND[o] != person for o in own) or turn < 61 and 'RATL_AI_FROM_TURN_61' in own: continue
                a = s.args[k]
                for u in out:
                    if a.get('UnitType') == u or a.get('Domain') == s.units[u][1]: out[u] += int(a['Amount'])
        return out
    def wishes(s, l):   # every value the computer has for a kind of unit, from whichever list
        ag = {t for t, in s.q('select a.TraitType from HistoricalAgendas h join AgendaTraits a using(AgendaType) where h.LeaderType=?', l)}; out = {}
        for i, v, f, a, b in s.q("select i.Item, i.Value, i.Favored, l.LeaderType, l.AgendaType from AiLists l join AiFavoredItems i using(ListType) where l.System='UnitPromotionClasses'"):
            if a in s.traits[l] or b in ag: out.setdefault(i[16:], []).append(v if f else ('not favoured', v))
        return out
    def ships(s, l): return sorted(v for v, a in s.q("select i.Value, l.LeaderType from AiLists l join AiFavoredItems i using(ListType) where Item='PSEUDOYIELD_UNIT_NAVAL_COMBAT' and ListType like 'RATL_%'") if a in s.traits[l])
def today(v, p, d, u):   # what a person playing the country gets, and what Russia and the like get either way
    if v == 'CIVILIZATION_ENGLAND' and d == 'DOMAIN_SEA': return 40
    if v == 'CIVILIZATION_ROME' and d == 'DOMAIN_SEA': return 25
    if v in ('CIVILIZATION_RUSSIA', 'CIVILIZATION_RWW_USSR') and p == 'PROMOTION_CLASS_INFANTRY': return 50
    if v == 'CIVILIZATION_GERMANY': return 50 if p == 'PROMOTION_CLASS_SUBMARINE' else 20 if d == 'DOMAIN_LAND' and u in fighters else 0
    return 0
bare, off, on = Game(), Game('Leanings', 'Countries'), Game('Leanings', 'Navy', 'Countries'); alone = Game('Navy')
fighters = {u for u, in bare.q('select UnitType from Units where Combat>0 or RangedCombat>0 or Bombard>0')}
DUTCH = {v for v, in bare.q("select CivilizationType from CivilizationTraits where TraitType='TRAIT_CIVILIZATION_GROTE_RIVIEREN'")}
count = [0, 0, 0]; twelve = {'CIVILIZATION_'+n: d for n, d in want.items()}
if len(twelve) != 12 or not set(twelve) <= {v for _, v in bare.leaders}: bad.append('not twelve countries in the game')
known = {x[16:] for x, in bare.q('select PromotionClassType from UnitPromotionClasses')}
for v, d in twelve.items():
    if set(d['speed_percent']) != set(d['wish']) or set(d['wish']) - known: bad.append((v, 'kinds of unit', set(d['wish']) ^ set(d['speed_percent']), set(d['wish']) - known))
for name, g, navy in ('ships checkbox off', off, 0), ('ships checkbox on', on, 1):
    for l, v in g.leaders:
        d = twelve.get(v); late = bool(d and 'ships_from_turn' in d); ai = g.speed(l, v, False); me = g.speed(l, v, True); w = g.wishes(l); soon = g.speed(l, v, False, 60)
        if late and (d['ships_from_turn'] != 61 or v != 'CIVILIZATION_AMERICA'): bad.append((l, 'ships from which turn'))
        sea = {(g.units[u][0] or '')[16:] for u in ai if g.units[u][1] == 'DOMAIN_SEA'}
        for u in ai:
            if soon[u] != (0 if late and g.units[u][1] == 'DOMAIN_SEA' else ai[u]): bad.append((name, l, 'on turn 60', u, soon[u]))
        if late and sea & set(w) != {'NAVAL_CARRIER'}: bad.append((name, l, 'wishes for ships before turn 61', w))
        for u in ai:
            p, dom, _, _ = g.units[u]; k = (p or '')[16:]
            t = 35 if v in DUTCH and u == 'UNIT_SETTLER' else today(v, p, dom, u)
            if me[u] != t: bad.append((name, l, 'a person gets', u, me[u], 'not', t))
            fast = 50 * navy * ('TRAIT_RATL_NAVY' in g.traits[l]) * (dom == 'DOMAIN_SEA')
            e = d['speed_percent'].get(k, 0) if d else t + fast
            if ai[u] != e: bad.append((name, l, 'the computer gets', u, ai[u], 'not', e))
            count[0] += 1; count[2] += bool(d)
        if d:
            for k, x in d['wish'].items():
                if w.get(k, []) != ([x] if x else []): bad.append((name, l, 'wish', k, w.get(k), 'not', x))
                count[1] += 1
            rest = {k: x for k, x in bare.wishes(l).items() if k not in d['wish']}
            if {k: x for k, x in w.items() if k not in d['wish']} != rest: bad.append((name, l, 'other wishes changed'))
        else:
            old = {k: sorted(x) for k, x in bare.wishes(l).items()}
            if navy and 'TRAIT_RATL_NAVY' in g.traits[l]:
                for k in ('DESTROYER', 'TORPEDO_BOAT', 'CORVETTE'): old[k] = sorted(old.get(k, [])+[50])
            if v == 'CIVILIZATION_RUSSIA': old['INFANTRY'] = sorted(old.get('INFANTRY', [])+[100])
            if {k: sorted(x) for k, x in w.items()} != old: bad.append((name, l, 'wishes changed', w, old))
        own = {'CIVILIZATION_ENGLAND': [50], 'CIVILIZATION_ROME': [25], 'CIVILIZATION_GERMANY': [25]}.get(v, [])
        if g.ships(l) != sorted(own+(alone.ships(l) if navy and not late else [])): bad.append((name, l, 'general wish for warships', g.ships(l)))
gone = {(x, i, n) for x, i, n in bare.q("select ListType, Item, Value from AiFavoredItems")} - set(on.q("select ListType, Item, Value from AiFavoredItems")); gone = sorted(x for x in gone if x[1] != 'Foreign Continent')
print("Relive's own wishes replaced:", len(gone), [(x, i[16:], n) for x, i, n in gone])
# The game has an older SQLite than this one: it stops at the first statement it does not know and skips the rest of the file.
for f in sorted(os.listdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ReliveAtlantic', 'Data'))):
    text = re.sub(r'--[^\n]*|\'[^\']*\'', '', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ReliveAtlantic', 'Data', f), encoding='utf-8').read())
    new = re.findall(r'(?i)\(\s*[\w.]+(?:\s*,\s*[\w.]+)+\s*\)\s*(?:=|<>|(?:NOT\s+)?IN\b)|\bOVER\s*\(|\bON\s+CONFLICT\b[^;]*\bDO\b|\bRETURNING\b|\bUPDATE\s+\w+\s+SET[^;]*\bFROM\s+\w+\s+\w+\s+WHERE\b(?=[^()]*;)|\bFILTER\s*\(|\b(?:TRUE|FALSE|MATERIALIZED|IIF)\b', text)
    if new: bad.append((f, 'too new for the game', new))
if on.q("select RequirementType, Name, Value from RequirementSetRequirements join Requirements using(RequirementId) left join RequirementArguments using(RequirementId) where RequirementSetId='RATL_AI_FROM_TURN_61' order by 1") != [('REQUIREMENT_GAME_TURN_ATLEAST', 'MinGameTurn', '61'), ('REQUIREMENT_PLAYER_IS_HUMAN', None, None)]: bad.append('turn 61 condition')
if on.q("select l.LeaderType, l.AgendaType, i.Value from AiLists l join AiFavoredItems i using(ListType) where ListType='RATL_Late_PseudoYields'") != [(None, None, 800)]: bad.append('late wish for warships')
if [l for l, v in on.leaders if v == 'CIVILIZATION_AMERICA' and on.q("select 1 from AiLists join AiFavoredItems using(ListType) where Item='PSEUDOYIELD_UNIT_NAVAL_COMBAT' and Value>25 and (LeaderType in (select TraitType from LeaderTraits where LeaderType=?) or AgendaType in (select a.TraitType from HistoricalAgendas h join AgendaTraits a using(AgendaType) where h.LeaderType=?))", l, l)]: bad.append('an American leader still wants warships early')
if on.q("select t.TraitType, m.ModifierType, m.OwnerRequirementSetId, m.SubjectRequirementSetId, a.Name, a.Value from TraitModifiers t join Modifiers m using(ModifierId) join ModifierArguments a using(ModifierId) where ModifierId='RATL_CHEAPER_UNITS'") != [('TRAIT_RATL_AMERICA', 'MODIFIER_PLAYER_ADJUST_UNIT_MAINTENANCE_DISCOUNT', 'PLAYER_IS_AI', None, 'Amount', '1')]: bad.append('cheaper units for the US played by the computer')
if on.q("select name from sqlite_master where name like 'RATL_%'"): bad.append('a table of ours was left behind')
print('compared: %d speeds for a computer and for a person each (%d of them in the twelve countries), %d wishes;' % (count[0], count[2], count[1]), len(on.q("select 1 from Modifiers where ModifierId like 'RATL_FAST_%' or ModifierId like 'RATL_LATE_%'")), 'shared bonuses')
def action(i): e = [x for x in mod.getElementsByTagName('UpdateDatabase') if x.getAttribute('id') == i][0]; return e.getAttribute('criteria'), int(txt(e.getElementsByTagName('LoadOrder')[0]))
if action('RATL_COUNTRIES')[0] != 'RATL_Leanings' or action('RATL_COUNTRIES')[1] <= max(action('RATL_LEANINGS')[1], action('RATL_NAVY')[1]): bad.append('Countries.sql does not load after Leanings.sql and Navy.sql')
print('PROBLEMS' if bad else 'ALL CHECKS PASSED', *bad, sep='\n')
