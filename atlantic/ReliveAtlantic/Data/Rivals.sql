-- Part of the checkbox "Historical starting cities": computer-played Russia and France build 35% more, and Russia's land units fight better
-- at home. Without it Germany, Italy, Austria-Hungary and the Ottomans win almost every simulated war. A human Russia or France gets nothing.
INSERT INTO Requirements (RequirementId, RequirementType) VALUES ('RATL_REQ_IN_OWN_LAND_2', 'REQUIREMENT_UNIT_IN_OWNER_TERRITORY');
INSERT INTO RequirementSets (RequirementSetId, RequirementSetType) VALUES ('RATL_UNIT_IN_OWN_LAND_2', 'REQUIREMENTSET_TEST_ALL');
INSERT INTO RequirementSetRequirements (RequirementSetId, RequirementId) VALUES ('RATL_UNIT_IN_OWN_LAND_2', 'RATL_REQ_IN_OWN_LAND_2');
INSERT INTO Modifiers (ModifierId, ModifierType, OwnerRequirementSetId, SubjectRequirementSetId) VALUES
	('RATL_RUS_PROD',      'MODIFIER_PLAYER_CITIES_ADJUST_CITY_YIELD_MODIFIER', 'PLAYER_IS_AI', NULL),
	('RATL_FRA_PROD',      'MODIFIER_PLAYER_CITIES_ADJUST_CITY_YIELD_MODIFIER', 'PLAYER_IS_AI', NULL),
	('RATL_RUS_HOME',      'MODIFIER_PLAYER_UNITS_ATTACH_MODIFIER',             'PLAYER_IS_AI', 'REQUIREMENTS_UNIT_LAND_DOMAIN'),
	('RATL_RUS_HOME_UNIT', 'MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH',              NULL,           'RATL_UNIT_IN_OWN_LAND_2');
INSERT INTO ModifierArguments (ModifierId, Name, Value) VALUES
	('RATL_RUS_PROD',      'YieldType', 'YIELD_PRODUCTION'),
	('RATL_RUS_PROD',      'Amount', 35),
	('RATL_FRA_PROD',      'YieldType', 'YIELD_PRODUCTION'),
	('RATL_FRA_PROD',      'Amount', 35),
	('RATL_RUS_HOME',      'ModifierId', 'RATL_RUS_HOME_UNIT'),
	('RATL_RUS_HOME_UNIT', 'Amount', 5);
INSERT INTO ModifierStrings (ModifierId, Context, Text) VALUES ('RATL_RUS_HOME_UNIT', 'Preview', 'LOC_RATL_HOME_PREVIEW');
INSERT INTO TraitModifiers (TraitType, ModifierId) VALUES
	('TRAIT_CIVILIZATION_MOTHER_RUSSIA', 'RATL_RUS_PROD'),
	('TRAIT_CIVILIZATION_MOTHER_RUSSIA', 'RATL_RUS_HOME'),
	('TRAIT_CIVILIZATION_LEF',           'RATL_FRA_PROD'),
	-- The USSR, Vichy France and Free France
	('TRAIT_CIVILIZATION_RWW_COMMUNIST_NATIONALISM', 'RATL_RUS_PROD'),
	('TRAIT_CIVILIZATION_RWW_COMMUNIST_NATIONALISM', 'RATL_RUS_HOME'),
	('TRAIT_CIVILIZATION_RWW_WFH',       'RATL_FRA_PROD'),
	('TRAIT_CIVILIZATION_RWW_FFF',       'RATL_FRA_PROD');
