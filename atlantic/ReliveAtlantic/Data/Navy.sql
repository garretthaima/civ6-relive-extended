-- Setup checkbox "Computer countries build more ships".

-- 1. For every country. A computer player orders most of its warships for its sea patrol ("Naval Superiority"). The game's own rule is that
-- all of that force are ships (MinPercentage 1). Relive has 20 there, and 3 close-combat and 2 ranged units: in the logs of our test games land
-- units filled the force, and countries ordered more of them for it (Germany a machine gun, Spain colonial guards) in place of ships.
-- Now it is ships only again, at least 3 of the kinds that need no iron (corvettes, torpedo boats, destroyers). Cruisers and battleships
-- may join but are not required: they need iron, and a force that lacks its minimum never sails.
UPDATE OpTeamRequirements SET MinPercentage = 1 WHERE TeamName = 'Naval Superiority Force' AND AiType = 'UNITTYPE_NAVAL';
UPDATE OpTeamRequirements SET MinNumber = 0 WHERE TeamName = 'Naval Superiority Force' AND AiType = 'UNITTYPE_RANGED';

-- 2. For countries with a coast that built next to no ships, whoever leads them. Not Britain, Italy and Norway, which build them already, and not
-- nearly landlocked Poland.
INSERT INTO Types (Type, Kind) VALUES ('TRAIT_RATL_NAVY', 'KIND_TRAIT');
INSERT INTO Traits (TraitType, InternalOnly) VALUES ('TRAIT_RATL_NAVY', 1);
INSERT INTO LeaderTraits (LeaderType, TraitType) SELECT LeaderType, 'TRAIT_RATL_NAVY' FROM CivilizationLeaders WHERE CivilizationType IN (
	'CIVILIZATION_GERMANY', 'CIVILIZATION_RWW_AUSTRIA_HUNGARY', 'CIVILIZATION_OTTOMAN', 'CIVILIZATION_AMERICA', 'CIVILIZATION_RWW_FINLAND',
	'CIVILIZATION_RUSSIA', 'CIVILIZATION_RWW_USSR',
	'CIVILIZATION_FRANCE', 'CIVILIZATION_RWW_FREE_FRANCE', 'CIVILIZATION_RWW_VICHY_FRANCE',
	'CIVILIZATION_SPAIN', 'CIVILIZATION_RWW_SPAIN_REPUBLIC', 'CIVILIZATION_RWW_NATIONALIST_SPAIN');
-- Ships built 50% faster, only while the computer plays the country.
INSERT INTO Modifiers (ModifierId, ModifierType, OwnerRequirementSetId) VALUES
	('RATL_NAVY_SHIPS',      'MODIFIER_PLAYER_CITIES_ATTACH_MODIFIER',      'PLAYER_IS_AI'),
	('RATL_NAVY_SHIPS_CITY', 'MODIFIER_CITY_ADJUST_UNIT_DOMAIN_PRODUCTION', NULL);
INSERT INTO ModifierArguments (ModifierId, Name, Value) VALUES
	('RATL_NAVY_SHIPS',      'ModifierId', 'RATL_NAVY_SHIPS_CITY'),
	('RATL_NAVY_SHIPS_CITY', 'Domain', 'DOMAIN_SEA'),
	('RATL_NAVY_SHIPS_CITY', 'Amount', 50);
INSERT INTO TraitModifiers (TraitType, ModifierId) VALUES ('TRAIT_RATL_NAVY', 'RATL_NAVY_SHIPS');
-- A stronger wish for warships, above all for those that need no iron.
INSERT INTO AiListTypes (ListType) VALUES ('RATL_Navy_PseudoYields'), ('RATL_Navy_UnitBuilds');
INSERT INTO AiLists (ListType, LeaderType, System) VALUES
	('RATL_Navy_PseudoYields', 'TRAIT_RATL_NAVY', 'PseudoYields'),
	('RATL_Navy_UnitBuilds',   'TRAIT_RATL_NAVY', 'UnitPromotionClasses');
INSERT INTO AiFavoredItems (ListType, Item, Favored, Value) VALUES
	('RATL_Navy_PseudoYields', 'PSEUDOYIELD_UNIT_NAVAL_COMBAT', 1, 50),
	('RATL_Navy_UnitBuilds',   'PROMOTION_CLASS_DESTROYER',     1, 50),
	('RATL_Navy_UnitBuilds',   'PROMOTION_CLASS_TORPEDO_BOAT',  1, 50),
	('RATL_Navy_UnitBuilds',   'PROMOTION_CLASS_CORVETTE',      1, 50);
