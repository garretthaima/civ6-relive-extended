-- Country bonuses, behind the setup checkbox "Country bonuses". They are added to Relive's own country traits; nothing of Relive's is changed.
-- The sizes come from tools/war.py (tools/leanings). All ids start with RATL_.

INSERT INTO Requirements (RequirementId, RequirementType) VALUES ('RATL_REQ_IN_OWN_LAND', 'REQUIREMENT_UNIT_IN_OWNER_TERRITORY');
INSERT INTO RequirementSets (RequirementSetId, RequirementSetType) VALUES ('RATL_UNIT_IN_OWN_LAND', 'REQUIREMENTSET_TEST_ALL');
INSERT INTO RequirementSetRequirements (RequirementSetId, RequirementId) VALUES ('RATL_UNIT_IN_OWN_LAND', 'RATL_REQ_IN_OWN_LAND');

-- Britain and Italy: ships built faster, in every city.
INSERT INTO Modifiers (ModifierId, ModifierType) VALUES
	('RATL_ENG_SHIPS',      'MODIFIER_PLAYER_CITIES_ATTACH_MODIFIER'),
	('RATL_ENG_SHIPS_CITY', 'MODIFIER_CITY_ADJUST_UNIT_DOMAIN_PRODUCTION'),
	('RATL_ITA_SHIPS',      'MODIFIER_PLAYER_CITIES_ATTACH_MODIFIER'),
	('RATL_ITA_SHIPS_CITY', 'MODIFIER_CITY_ADJUST_UNIT_DOMAIN_PRODUCTION');
INSERT INTO ModifierArguments (ModifierId, Name, Value) VALUES
	('RATL_ENG_SHIPS',      'ModifierId', 'RATL_ENG_SHIPS_CITY'),
	('RATL_ENG_SHIPS_CITY', 'Domain', 'DOMAIN_SEA'),
	('RATL_ENG_SHIPS_CITY', 'Amount', 40),
	('RATL_ITA_SHIPS',      'ModifierId', 'RATL_ITA_SHIPS_CITY'),
	('RATL_ITA_SHIPS_CITY', 'Domain', 'DOMAIN_SEA'),
	('RATL_ITA_SHIPS_CITY', 'Amount', 25);

-- France, Germany and Italy: land units fight better inside their own borders.
INSERT INTO Modifiers (ModifierId, ModifierType, SubjectRequirementSetId) VALUES
	('RATL_FRA_HOME',      'MODIFIER_PLAYER_UNITS_ATTACH_MODIFIER', 'REQUIREMENTS_UNIT_LAND_DOMAIN'),
	('RATL_FRA_HOME_UNIT', 'MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH',  'RATL_UNIT_IN_OWN_LAND'),
	('RATL_GER_HOME',      'MODIFIER_PLAYER_UNITS_ATTACH_MODIFIER', 'REQUIREMENTS_UNIT_LAND_DOMAIN'),
	('RATL_GER_HOME_UNIT', 'MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH',  'RATL_UNIT_IN_OWN_LAND'),
	('RATL_ITA_HOME',      'MODIFIER_PLAYER_UNITS_ATTACH_MODIFIER', 'REQUIREMENTS_UNIT_LAND_DOMAIN'),
	('RATL_ITA_HOME_UNIT', 'MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH',  'RATL_UNIT_IN_OWN_LAND');
INSERT INTO ModifierArguments (ModifierId, Name, Value) VALUES
	('RATL_FRA_HOME',      'ModifierId', 'RATL_FRA_HOME_UNIT'),
	('RATL_FRA_HOME_UNIT', 'Amount', 5),
	('RATL_GER_HOME',      'ModifierId', 'RATL_GER_HOME_UNIT'),
	('RATL_GER_HOME_UNIT', 'Amount', 3),
	('RATL_ITA_HOME',      'ModifierId', 'RATL_ITA_HOME_UNIT'),
	('RATL_ITA_HOME_UNIT', 'Amount', 2);
INSERT INTO ModifierStrings (ModifierId, Context, Text) VALUES
	('RATL_FRA_HOME_UNIT', 'Preview', 'LOC_RATL_HOME_PREVIEW'),
	('RATL_GER_HOME_UNIT', 'Preview', 'LOC_RATL_HOME_PREVIEW'),
	('RATL_ITA_HOME_UNIT', 'Preview', 'LOC_RATL_HOME_PREVIEW');

-- Netherlands
INSERT INTO Modifiers (ModifierId, ModifierType) VALUES
	('RATL_NED_SETTLERS', 'MODIFIER_PLAYER_UNITS_ADJUST_UNIT_PRODUCTION'),
	('RATL_NED_GROWTH',   'MODIFIER_PLAYER_CITIES_ADJUST_CITY_GROWTH');
INSERT INTO ModifierArguments (ModifierId, Name, Value) VALUES
	('RATL_NED_SETTLERS', 'UnitType', 'UNIT_SETTLER'),
	('RATL_NED_SETTLERS', 'Amount', 35),
	('RATL_NED_GROWTH',   'Amount', 20);

-- Germany: the game has no "all land fighters" production bonus, so one for each unit type Germany can build. Submarines 50, the rest 20.
CREATE TABLE RATL_GermanUnits (UnitType TEXT PRIMARY KEY, Amount INTEGER);
INSERT INTO RATL_GermanUnits
	SELECT UnitType, CASE WHEN PromotionClass = 'PROMOTION_CLASS_SUBMARINE' THEN 50 ELSE 20 END FROM Units
	WHERE MustPurchase = 0 AND (PromotionClass = 'PROMOTION_CLASS_SUBMARINE' OR Domain = 'DOMAIN_LAND' AND (Combat > 0 OR RangedCombat > 0 OR Bombard > 0))
	AND (TraitType IS NULL
		OR TraitType IN (SELECT TraitType FROM CivilizationTraits WHERE CivilizationType = 'CIVILIZATION_GERMANY')
		OR TraitType IN (SELECT t.TraitType FROM LeaderTraits t JOIN CivilizationLeaders c ON c.LeaderType = t.LeaderType WHERE c.CivilizationType = 'CIVILIZATION_GERMANY'));
INSERT INTO Modifiers (ModifierId, ModifierType) SELECT 'RATL_GER_' || UnitType, 'MODIFIER_PLAYER_UNITS_ADJUST_UNIT_PRODUCTION' FROM RATL_GermanUnits;
INSERT INTO ModifierArguments (ModifierId, Name, Value) SELECT 'RATL_GER_' || UnitType, 'UnitType', UnitType FROM RATL_GermanUnits;
INSERT INTO ModifierArguments (ModifierId, Name, Value) SELECT 'RATL_GER_' || UnitType, 'Amount', Amount FROM RATL_GermanUnits;
INSERT INTO TraitModifiers (TraitType, ModifierId) SELECT 'TRAIT_CIVILIZATION_RUHR_VALLEY_INDUSTRIALIZATION', 'RATL_GER_' || UnitType FROM RATL_GermanUnits;
DROP TABLE RATL_GermanUnits;

INSERT INTO TraitModifiers (TraitType, ModifierId) VALUES
	('TRAIT_LEADER_PAX_BRITANNICA',                      'RATL_ENG_SHIPS'),
	('TRAIT_CIVILIZATION_ALL_ROADS_TO_ROME',             'RATL_ITA_SHIPS'),
	('TRAIT_CIVILIZATION_ALL_ROADS_TO_ROME',             'RATL_ITA_HOME'),
	('TRAIT_CIVILIZATION_LEF',                           'RATL_FRA_HOME'),
	('TRAIT_CIVILIZATION_RWW_WFH',                       'RATL_FRA_HOME'),      -- Vichy France
	('TRAIT_CIVILIZATION_RWW_FFF',                       'RATL_FRA_HOME'),      -- Free France
	('TRAIT_CIVILIZATION_RUHR_VALLEY_INDUSTRIALIZATION', 'RATL_GER_HOME'),
	('TRAIT_CIVILIZATION_GROTE_RIVIEREN',                'RATL_NED_SETTLERS'),
	('TRAIT_CIVILIZATION_GROTE_RIVIEREN',                'RATL_NED_GROWTH');

-- Computer players: a stronger wish for warships. Relive uses 100 for Churchill and George V, and has none for Lloyd George.
INSERT INTO AiListTypes (ListType) VALUES ('RATL_Eng_PseudoYields'), ('RATL_Ita_PseudoYields'), ('RATL_Ger_PseudoYields');
INSERT INTO AiLists (ListType, LeaderType, System) VALUES
	('RATL_Eng_PseudoYields', 'TRAIT_LEADER_PAX_BRITANNICA', 'PseudoYields'),
	('RATL_Ita_PseudoYields', 'TRAIT_CIVILIZATION_ALL_ROADS_TO_ROME', 'PseudoYields'),
	('RATL_Ger_PseudoYields', 'TRAIT_CIVILIZATION_RUHR_VALLEY_INDUSTRIALIZATION', 'PseudoYields');
INSERT INTO AiFavoredItems (ListType, Item, Favored, Value) VALUES
	('RATL_Eng_PseudoYields', 'PSEUDOYIELD_UNIT_NAVAL_COMBAT', 1, 50),
	('RATL_Ita_PseudoYields', 'PSEUDOYIELD_UNIT_NAVAL_COMBAT', 1, 25),
	('RATL_Ger_PseudoYields', 'PSEUDOYIELD_UNIT_NAVAL_COMBAT', 1, 25);

-- Computer players: Relive gives these leaders +100 or +120 for a site on another continent. On this map that sent Britain's first settler
-- to the far south-east corner for 36 turns, so here nearby land counts first. The other countries' settings stay as they are.
UPDATE AiFavoredItems SET Value = 0 WHERE Item = 'Foreign Continent' AND ListType IN
	('Churchill_Settle', 'DLG_Settle', 'George_V_Settle', 'DeGaulle_Settle', 'Wilhelmina_Settle');
