-- Part of the checkbox "Country bonuses": what computer-played countries like to build, after what they had in the two world wars, evened out for play.
-- For each kind of unit, how much faster it is built (percent) and how much the computer wants it (Relive's own wishes go up to 50).
-- The same numbers are in tools/leanings/countries.json, and tools/check_leanings.py compares them.
-- For these twelve countries they take the place of the faster building and the wishes in Leanings.sql and Navy.sql. So this file has to load after
-- both (see the LoadOrder in the .modinfo). People get nothing from it: they keep the bonuses in Leanings.sql.
CREATE TABLE RATL_Numbers (Country TEXT, Class TEXT, Speed INTEGER, Wish INTEGER, PRIMARY KEY (Country, Class));
INSERT INTO RATL_Numbers (Country, Class, Speed, Wish) VALUES
	('AMERICA', 'AA', 35, 75), ('AMERICA', 'ARTILLERY', 50, 100), ('AMERICA', 'AT_GUN', 35, 75), ('AMERICA', 'AT_INFANTRY', 35, 75),
	('AMERICA', 'AT_TANK', 35, 75), ('AMERICA', 'BATTLESHIP', 50, 0), ('AMERICA', 'BOMBER', 50, 100), ('AMERICA', 'CORVETTE', 50, 0),
	('AMERICA', 'DESTROYER', 50, 0), ('AMERICA', 'FIGHTER', 50, 100), ('AMERICA', 'FIGHTER_BOMBER', 35, 75), ('AMERICA', 'HEAVY_CRUISER', 50, 0),
	('AMERICA', 'HEAVY_TANK', 35, 75), ('AMERICA', 'INFANTRY', 50, 100), ('AMERICA', 'LIGHT_CAVALRY', 35, 75), ('AMERICA', 'LIGHT_CRUISER', 50, 0),
	('AMERICA', 'LIGHT_TANK', 35, 75), ('AMERICA', 'MARINE', 50, 100), ('AMERICA', 'MECH_INFANTRY', 50, 100), ('AMERICA', 'MEDIUM_TANK', 50, 100),
	('AMERICA', 'MG', 35, 75), ('AMERICA', 'MORTAR', 35, 75), ('AMERICA', 'NAVAL_CARRIER', 50, 3000), ('AMERICA', 'PARATROOPER', 35, 75),
	('AMERICA', 'SNIPER', 35, 75), ('AMERICA', 'SPA', 35, 75), ('AMERICA', 'SPAAG', 35, 75), ('AMERICA', 'SUBMARINE', 50, 0),
	('AMERICA', 'TORPEDO_BOAT', 50, 0), ('AMERICA', 'TORPEDO_BOMBER', 35, 75),
	('RWW_USSR', 'AA', 35, 75), ('RWW_USSR', 'ARTILLERY', 50, 100), ('RWW_USSR', 'AT_GUN', 35, 75), ('RWW_USSR', 'AT_INFANTRY', 35, 75),
	('RWW_USSR', 'AT_TANK', 35, 75), ('RWW_USSR', 'BATTLESHIP', 10, 25), ('RWW_USSR', 'BOMBER', 35, 75), ('RWW_USSR', 'CORVETTE', 0, 0),
	('RWW_USSR', 'DESTROYER', 10, 25), ('RWW_USSR', 'FIGHTER', 35, 75), ('RWW_USSR', 'FIGHTER_BOMBER', 50, 100), ('RWW_USSR', 'HEAVY_CRUISER', 0, 0),
	('RWW_USSR', 'HEAVY_TANK', 35, 75), ('RWW_USSR', 'INFANTRY', 50, 100), ('RWW_USSR', 'LIGHT_CAVALRY', 35, 75), ('RWW_USSR', 'LIGHT_CRUISER', 10, 25),
	('RWW_USSR', 'LIGHT_TANK', 35, 75), ('RWW_USSR', 'MARINE', 35, 75), ('RWW_USSR', 'MECH_INFANTRY', 35, 75), ('RWW_USSR', 'MEDIUM_TANK', 50, 100),
	('RWW_USSR', 'MG', 50, 100), ('RWW_USSR', 'MORTAR', 50, 100), ('RWW_USSR', 'NAVAL_CARRIER', 0, -50), ('RWW_USSR', 'PARATROOPER', 35, 75),
	('RWW_USSR', 'SNIPER', 50, 100), ('RWW_USSR', 'SPA', 35, 75), ('RWW_USSR', 'SPAAG', 35, 75), ('RWW_USSR', 'SUBMARINE', 35, 75),
	('RWW_USSR', 'TORPEDO_BOAT', 50, 100), ('RWW_USSR', 'TORPEDO_BOMBER', 35, 75),
	('GERMANY', 'AA', 35, 75), ('GERMANY', 'ARTILLERY', 35, 75), ('GERMANY', 'AT_GUN', 35, 75), ('GERMANY', 'AT_INFANTRY', 35, 75),
	('GERMANY', 'AT_TANK', 35, 75), ('GERMANY', 'BATTLESHIP', 10, 25), ('GERMANY', 'BOMBER', 20, 50), ('GERMANY', 'CORVETTE', 0, 0),
	('GERMANY', 'DESTROYER', 10, 25), ('GERMANY', 'FIGHTER', 35, 75), ('GERMANY', 'FIGHTER_BOMBER', 35, 75), ('GERMANY', 'HEAVY_CRUISER', 10, 25),
	('GERMANY', 'HEAVY_TANK', 20, 50), ('GERMANY', 'INFANTRY', 35, 75), ('GERMANY', 'LIGHT_CAVALRY', 0, 0), ('GERMANY', 'LIGHT_CRUISER', 0, 0),
	('GERMANY', 'LIGHT_TANK', 10, 25), ('GERMANY', 'MARINE', 0, 0), ('GERMANY', 'MECH_INFANTRY', 35, 75), ('GERMANY', 'MEDIUM_TANK', 50, 100),
	('GERMANY', 'MG', 35, 75), ('GERMANY', 'MORTAR', 20, 50), ('GERMANY', 'NAVAL_CARRIER', 0, -50), ('GERMANY', 'PARATROOPER', 20, 50),
	('GERMANY', 'SNIPER', 20, 50), ('GERMANY', 'SPA', 35, 75), ('GERMANY', 'SPAAG', 35, 75), ('GERMANY', 'SUBMARINE', 50, 1000),
	('GERMANY', 'TORPEDO_BOAT', 20, 50), ('GERMANY', 'TORPEDO_BOMBER', 0, 0),
	('ENGLAND', 'AA', 35, 75), ('ENGLAND', 'ARTILLERY', 35, 75), ('ENGLAND', 'AT_GUN', 20, 50), ('ENGLAND', 'AT_INFANTRY', 20, 50),
	('ENGLAND', 'AT_TANK', 20, 50), ('ENGLAND', 'BATTLESHIP', 50, 100), ('ENGLAND', 'BOMBER', 35, 75), ('ENGLAND', 'CORVETTE', 50, 100),
	('ENGLAND', 'DESTROYER', 50, 100), ('ENGLAND', 'FIGHTER', 35, 75), ('ENGLAND', 'FIGHTER_BOMBER', 10, 25), ('ENGLAND', 'HEAVY_CRUISER', 20, 50),
	('ENGLAND', 'HEAVY_TANK', 20, 50), ('ENGLAND', 'INFANTRY', 10, 25), ('ENGLAND', 'LIGHT_CAVALRY', 0, 0), ('ENGLAND', 'LIGHT_CRUISER', 10, 25),
	('ENGLAND', 'LIGHT_TANK', 10, 25), ('ENGLAND', 'MARINE', 20, 50), ('ENGLAND', 'MECH_INFANTRY', 20, 50), ('ENGLAND', 'MEDIUM_TANK', 20, 50),
	('ENGLAND', 'MG', 20, 50), ('ENGLAND', 'MORTAR', 20, 50), ('ENGLAND', 'NAVAL_CARRIER', 50, 100), ('ENGLAND', 'PARATROOPER', 20, 50),
	('ENGLAND', 'SNIPER', 20, 50), ('ENGLAND', 'SPA', 20, 50), ('ENGLAND', 'SPAAG', 35, 75), ('ENGLAND', 'SUBMARINE', 20, 50),
	('ENGLAND', 'TORPEDO_BOAT', 10, 25), ('ENGLAND', 'TORPEDO_BOMBER', 20, 50),
	('FRANCE', 'AA', 0, 0), ('FRANCE', 'ARTILLERY', 35, 75), ('FRANCE', 'AT_GUN', 20, 50), ('FRANCE', 'AT_INFANTRY', 20, 50),
	('FRANCE', 'AT_TANK', 20, 50), ('FRANCE', 'BATTLESHIP', 20, 50), ('FRANCE', 'BOMBER', 10, 25), ('FRANCE', 'CORVETTE', 20, 50),
	('FRANCE', 'DESTROYER', 35, 75), ('FRANCE', 'FIGHTER', 20, 50), ('FRANCE', 'FIGHTER_BOMBER', 10, 25), ('FRANCE', 'HEAVY_CRUISER', 10, 25),
	('FRANCE', 'HEAVY_TANK', 20, 50), ('FRANCE', 'INFANTRY', 20, 50), ('FRANCE', 'LIGHT_CAVALRY', 10, 25), ('FRANCE', 'LIGHT_CRUISER', 20, 50),
	('FRANCE', 'LIGHT_TANK', 35, 75), ('FRANCE', 'MARINE', 0, 0), ('FRANCE', 'MECH_INFANTRY', 20, 50), ('FRANCE', 'MEDIUM_TANK', 10, 25),
	('FRANCE', 'MG', 20, 50), ('FRANCE', 'MORTAR', 10, 25), ('FRANCE', 'NAVAL_CARRIER', 0, 0), ('FRANCE', 'PARATROOPER', 0, 0),
	('FRANCE', 'SNIPER', 0, 0), ('FRANCE', 'SPA', 0, 0), ('FRANCE', 'SPAAG', 0, 0), ('FRANCE', 'SUBMARINE', 20, 50),
	('FRANCE', 'TORPEDO_BOAT', 0, 0), ('FRANCE', 'TORPEDO_BOMBER', 0, 0),
	('ROME', 'AA', 10, 25), ('ROME', 'ARTILLERY', 10, 25), ('ROME', 'AT_GUN', 10, 25), ('ROME', 'AT_INFANTRY', 10, 25),
	('ROME', 'AT_TANK', 10, 25), ('ROME', 'BATTLESHIP', 20, 50), ('ROME', 'BOMBER', 20, 50), ('ROME', 'CORVETTE', 10, 25),
	('ROME', 'DESTROYER', 10, 25), ('ROME', 'FIGHTER', 20, 50), ('ROME', 'FIGHTER_BOMBER', 10, 25), ('ROME', 'HEAVY_CRUISER', 20, 50),
	('ROME', 'HEAVY_TANK', 0, -50), ('ROME', 'INFANTRY', 20, 50), ('ROME', 'LIGHT_CAVALRY', 10, 25), ('ROME', 'LIGHT_CRUISER', 20, 50),
	('ROME', 'LIGHT_TANK', 35, 75), ('ROME', 'MARINE', 10, 25), ('ROME', 'MECH_INFANTRY', 10, 25), ('ROME', 'MEDIUM_TANK', 10, 25),
	('ROME', 'MG', 10, 25), ('ROME', 'MORTAR', 20, 50), ('ROME', 'NAVAL_CARRIER', 0, -50), ('ROME', 'PARATROOPER', 10, 25),
	('ROME', 'SNIPER', 0, 0), ('ROME', 'SPA', 0, 0), ('ROME', 'SPAAG', 10, 25), ('ROME', 'SUBMARINE', 35, 75),
	('ROME', 'TORPEDO_BOAT', 35, 75), ('ROME', 'TORPEDO_BOMBER', 20, 50),
	('RWW_POLAND', 'AA', 0, 0), ('RWW_POLAND', 'ARTILLERY', 10, 25), ('RWW_POLAND', 'AT_GUN', 20, 50), ('RWW_POLAND', 'AT_INFANTRY', 20, 50),
	('RWW_POLAND', 'AT_TANK', 20, 50), ('RWW_POLAND', 'BATTLESHIP', 0, -50), ('RWW_POLAND', 'BOMBER', 10, 25), ('RWW_POLAND', 'CORVETTE', 0, 0),
	('RWW_POLAND', 'DESTROYER', 10, 25), ('RWW_POLAND', 'FIGHTER', 10, 25), ('RWW_POLAND', 'FIGHTER_BOMBER', 20, 50), ('RWW_POLAND', 'HEAVY_CRUISER', 0, -50),
	('RWW_POLAND', 'HEAVY_TANK', 0, -50), ('RWW_POLAND', 'INFANTRY', 35, 75), ('RWW_POLAND', 'LIGHT_CAVALRY', 35, 75), ('RWW_POLAND', 'LIGHT_CRUISER', 0, -50),
	('RWW_POLAND', 'LIGHT_TANK', 20, 50), ('RWW_POLAND', 'MARINE', 0, 0), ('RWW_POLAND', 'MECH_INFANTRY', 10, 25), ('RWW_POLAND', 'MEDIUM_TANK', 0, 0),
	('RWW_POLAND', 'MG', 20, 50), ('RWW_POLAND', 'MORTAR', 10, 25), ('RWW_POLAND', 'NAVAL_CARRIER', 0, -50), ('RWW_POLAND', 'PARATROOPER', 10, 25),
	('RWW_POLAND', 'SNIPER', 10, 25), ('RWW_POLAND', 'SPA', 0, 0), ('RWW_POLAND', 'SPAAG', 0, 0), ('RWW_POLAND', 'SUBMARINE', 10, 25),
	('RWW_POLAND', 'TORPEDO_BOAT', 0, 0), ('RWW_POLAND', 'TORPEDO_BOMBER', 0, 0),
	('RWW_FINLAND', 'AA', 10, 25), ('RWW_FINLAND', 'ARTILLERY', 10, 25), ('RWW_FINLAND', 'AT_GUN', 10, 25), ('RWW_FINLAND', 'AT_INFANTRY', 10, 25),
	('RWW_FINLAND', 'AT_TANK', 10, 25), ('RWW_FINLAND', 'BATTLESHIP', 0, -50), ('RWW_FINLAND', 'BOMBER', 10, 25), ('RWW_FINLAND', 'CORVETTE', 0, 0),
	('RWW_FINLAND', 'DESTROYER', 0, -50), ('RWW_FINLAND', 'FIGHTER', 35, 75), ('RWW_FINLAND', 'FIGHTER_BOMBER', 0, 0), ('RWW_FINLAND', 'HEAVY_CRUISER', 0, -50),
	('RWW_FINLAND', 'HEAVY_TANK', 0, -50), ('RWW_FINLAND', 'INFANTRY', 35, 75), ('RWW_FINLAND', 'LIGHT_CAVALRY', 10, 25), ('RWW_FINLAND', 'LIGHT_CRUISER', 0, -50),
	('RWW_FINLAND', 'LIGHT_TANK', 0, 0), ('RWW_FINLAND', 'MARINE', 0, 0), ('RWW_FINLAND', 'MECH_INFANTRY', 0, 0), ('RWW_FINLAND', 'MEDIUM_TANK', 0, -50),
	('RWW_FINLAND', 'MG', 20, 50), ('RWW_FINLAND', 'MORTAR', 20, 50), ('RWW_FINLAND', 'NAVAL_CARRIER', 0, -50), ('RWW_FINLAND', 'PARATROOPER', 0, 0),
	('RWW_FINLAND', 'SNIPER', 35, 75), ('RWW_FINLAND', 'SPA', 0, 0), ('RWW_FINLAND', 'SPAAG', 10, 25), ('RWW_FINLAND', 'SUBMARINE', 10, 25),
	('RWW_FINLAND', 'TORPEDO_BOAT', 20, 50), ('RWW_FINLAND', 'TORPEDO_BOMBER', 0, 0),
	('NORWAY', 'AA', 0, 0), ('NORWAY', 'ARTILLERY', 10, 25), ('NORWAY', 'AT_GUN', 0, 0), ('NORWAY', 'AT_INFANTRY', 0, 0),
	('NORWAY', 'AT_TANK', 0, 0), ('NORWAY', 'BATTLESHIP', 0, -50), ('NORWAY', 'BOMBER', 0, 0), ('NORWAY', 'CORVETTE', 20, 50),
	('NORWAY', 'DESTROYER', 20, 50), ('NORWAY', 'FIGHTER', 10, 25), ('NORWAY', 'FIGHTER_BOMBER', 0, 0), ('NORWAY', 'HEAVY_CRUISER', 0, -50),
	('NORWAY', 'HEAVY_TANK', 0, -50), ('NORWAY', 'INFANTRY', 10, 25), ('NORWAY', 'LIGHT_CAVALRY', 10, 25), ('NORWAY', 'LIGHT_CRUISER', 0, -50),
	('NORWAY', 'LIGHT_TANK', 0, -50), ('NORWAY', 'MARINE', 0, 0), ('NORWAY', 'MECH_INFANTRY', 0, 0), ('NORWAY', 'MEDIUM_TANK', 0, -50),
	('NORWAY', 'MG', 10, 25), ('NORWAY', 'MORTAR', 0, 0), ('NORWAY', 'NAVAL_CARRIER', 0, -50), ('NORWAY', 'PARATROOPER', 0, 0),
	('NORWAY', 'SNIPER', 20, 50), ('NORWAY', 'SPA', 0, 0), ('NORWAY', 'SPAAG', 0, 0), ('NORWAY', 'SUBMARINE', 20, 50),
	('NORWAY', 'TORPEDO_BOAT', 35, 75), ('NORWAY', 'TORPEDO_BOMBER', 10, 25),
	('OTTOMAN', 'AA', 0, 0), ('OTTOMAN', 'ARTILLERY', 10, 25), ('OTTOMAN', 'AT_GUN', 0, 0), ('OTTOMAN', 'AT_INFANTRY', 0, 0),
	('OTTOMAN', 'AT_TANK', 0, 0), ('OTTOMAN', 'BATTLESHIP', 10, 25), ('OTTOMAN', 'BOMBER', 10, 25), ('OTTOMAN', 'CORVETTE', 0, 0),
	('OTTOMAN', 'DESTROYER', 10, 25), ('OTTOMAN', 'FIGHTER', 20, 50), ('OTTOMAN', 'FIGHTER_BOMBER', 10, 25), ('OTTOMAN', 'HEAVY_CRUISER', 0, -50),
	('OTTOMAN', 'HEAVY_TANK', 0, -50), ('OTTOMAN', 'INFANTRY', 10, 25), ('OTTOMAN', 'LIGHT_CAVALRY', 20, 50), ('OTTOMAN', 'LIGHT_CRUISER', 10, 25),
	('OTTOMAN', 'LIGHT_TANK', 10, 25), ('OTTOMAN', 'MARINE', 0, 0), ('OTTOMAN', 'MECH_INFANTRY', 0, 0), ('OTTOMAN', 'MEDIUM_TANK', 10, 25),
	('OTTOMAN', 'MG', 10, 25), ('OTTOMAN', 'MORTAR', 10, 25), ('OTTOMAN', 'NAVAL_CARRIER', 0, -50), ('OTTOMAN', 'PARATROOPER', 0, 0),
	('OTTOMAN', 'SNIPER', 0, 0), ('OTTOMAN', 'SPA', 0, 0), ('OTTOMAN', 'SPAAG', 0, 0), ('OTTOMAN', 'SUBMARINE', 10, 25),
	('OTTOMAN', 'TORPEDO_BOAT', 10, 25), ('OTTOMAN', 'TORPEDO_BOMBER', 0, 0),
	('RWW_SPAIN_REPUBLIC', 'AA', 0, 0), ('RWW_SPAIN_REPUBLIC', 'ARTILLERY', 10, 25), ('RWW_SPAIN_REPUBLIC', 'AT_GUN', 10, 25), ('RWW_SPAIN_REPUBLIC', 'AT_INFANTRY', 10, 25),
	('RWW_SPAIN_REPUBLIC', 'AT_TANK', 10, 25), ('RWW_SPAIN_REPUBLIC', 'BATTLESHIP', 10, 25), ('RWW_SPAIN_REPUBLIC', 'BOMBER', 10, 25), ('RWW_SPAIN_REPUBLIC', 'CORVETTE', 0, 0),
	('RWW_SPAIN_REPUBLIC', 'DESTROYER', 20, 50), ('RWW_SPAIN_REPUBLIC', 'FIGHTER', 35, 75), ('RWW_SPAIN_REPUBLIC', 'FIGHTER_BOMBER', 10, 25), ('RWW_SPAIN_REPUBLIC', 'HEAVY_CRUISER', 0, -50),
	('RWW_SPAIN_REPUBLIC', 'HEAVY_TANK', 0, -50), ('RWW_SPAIN_REPUBLIC', 'INFANTRY', 10, 25), ('RWW_SPAIN_REPUBLIC', 'LIGHT_CAVALRY', 10, 25), ('RWW_SPAIN_REPUBLIC', 'LIGHT_CRUISER', 10, 25),
	('RWW_SPAIN_REPUBLIC', 'LIGHT_TANK', 20, 50), ('RWW_SPAIN_REPUBLIC', 'MARINE', 0, 0), ('RWW_SPAIN_REPUBLIC', 'MECH_INFANTRY', 0, 0), ('RWW_SPAIN_REPUBLIC', 'MEDIUM_TANK', 0, -50),
	('RWW_SPAIN_REPUBLIC', 'MG', 10, 25), ('RWW_SPAIN_REPUBLIC', 'MORTAR', 10, 25), ('RWW_SPAIN_REPUBLIC', 'NAVAL_CARRIER', 0, -50), ('RWW_SPAIN_REPUBLIC', 'PARATROOPER', 0, 0),
	('RWW_SPAIN_REPUBLIC', 'SNIPER', 0, 0), ('RWW_SPAIN_REPUBLIC', 'SPA', 0, 0), ('RWW_SPAIN_REPUBLIC', 'SPAAG', 0, 0), ('RWW_SPAIN_REPUBLIC', 'SUBMARINE', 20, 50),
	('RWW_SPAIN_REPUBLIC', 'TORPEDO_BOAT', 10, 25), ('RWW_SPAIN_REPUBLIC', 'TORPEDO_BOMBER', 0, 0),
	('HUNGARY', 'AA', 10, 25), ('HUNGARY', 'ARTILLERY', 10, 25), ('HUNGARY', 'AT_GUN', 20, 50), ('HUNGARY', 'AT_INFANTRY', 20, 50),
	('HUNGARY', 'AT_TANK', 20, 50), ('HUNGARY', 'BATTLESHIP', 0, -50), ('HUNGARY', 'BOMBER', 10, 25), ('HUNGARY', 'CORVETTE', 0, -50),
	('HUNGARY', 'DESTROYER', 0, -50), ('HUNGARY', 'FIGHTER', 20, 50), ('HUNGARY', 'FIGHTER_BOMBER', 20, 50), ('HUNGARY', 'HEAVY_CRUISER', 0, -50),
	('HUNGARY', 'HEAVY_TANK', 0, 0), ('HUNGARY', 'INFANTRY', 10, 25), ('HUNGARY', 'LIGHT_CAVALRY', 20, 50), ('HUNGARY', 'LIGHT_CRUISER', 0, -50),
	('HUNGARY', 'LIGHT_TANK', 10, 25), ('HUNGARY', 'MARINE', 0, 0), ('HUNGARY', 'MECH_INFANTRY', 10, 25), ('HUNGARY', 'MEDIUM_TANK', 20, 50),
	('HUNGARY', 'MG', 10, 25), ('HUNGARY', 'MORTAR', 10, 25), ('HUNGARY', 'NAVAL_CARRIER', 0, -50), ('HUNGARY', 'PARATROOPER', 0, 0),
	('HUNGARY', 'SNIPER', 0, 0), ('HUNGARY', 'SPA', 0, 0), ('HUNGARY', 'SPAAG', 10, 25), ('HUNGARY', 'SUBMARINE', 0, -50),
	('HUNGARY', 'TORPEDO_BOAT', 0, -50), ('HUNGARY', 'TORPEDO_BOMBER', 0, 0);

-- The US gets its faster shipbuilding only from turn 61 on. From the first turn it built ships and little else: 25 of them by turn 60 in a test game,
-- and hardly any gold or army. Until then it wants ships only as long as it has fewer than ReliveAtlanticShortages.lua sets for the turn.
-- The one wish it does have from the start is for aircraft carriers, which it cannot build before it knows them. It is that high because the computer
-- thinks little of a carrier: with 100 or 1000 none was built in 250 turns, with 6000 ten of them in 15. The same goes for Germany's submarines: none with 100, seven in 15 turns with 2000. A country with some 30 ships builds none whatever the wish (5000 tried).
CREATE TABLE RATL_Late (Country TEXT, Class TEXT, PRIMARY KEY (Country, Class));
INSERT INTO RATL_Late SELECT n.Country, n.Class FROM RATL_Numbers n
	WHERE n.Country = 'AMERICA' AND EXISTS (SELECT 1 FROM Units u WHERE u.PromotionClass = 'PROMOTION_CLASS_' || n.Class AND u.Domain = 'DOMAIN_SEA');
INSERT INTO Requirements (RequirementId, RequirementType) VALUES ('RATL_REQ_TURN_61', 'REQUIREMENT_GAME_TURN_ATLEAST');
INSERT INTO RequirementArguments (RequirementId, Name, Value) VALUES ('RATL_REQ_TURN_61', 'MinGameTurn', '61');
INSERT INTO RequirementSets (RequirementSetId, RequirementSetType) VALUES ('RATL_AI_FROM_TURN_61', 'REQUIREMENTSET_TEST_ALL');
INSERT INTO RequirementSetRequirements (RequirementSetId, RequirementId)
	SELECT 'RATL_AI_FROM_TURN_61', RequirementId FROM RequirementSetRequirements WHERE RequirementSetId = 'PLAYER_IS_AI';
INSERT INTO RequirementSetRequirements (RequirementSetId, RequirementId) VALUES ('RATL_AI_FROM_TURN_61', 'RATL_REQ_TURN_61');

-- One trait for each country, for all its leaders.
INSERT INTO Types (Type, Kind) SELECT DISTINCT 'TRAIT_RATL_' || Country, 'KIND_TRAIT' FROM RATL_Numbers;
INSERT INTO Traits (TraitType, InternalOnly) SELECT DISTINCT 'TRAIT_RATL_' || Country, 1 FROM RATL_Numbers;
INSERT INTO LeaderTraits (LeaderType, TraitType) SELECT DISTINCT c.LeaderType, 'TRAIT_RATL_' || n.Country
	FROM RATL_Numbers n JOIN CivilizationLeaders c ON c.CivilizationType = 'CIVILIZATION_' || n.Country;
CREATE TABLE RATL_Leaders (LeaderType TEXT PRIMARY KEY);
INSERT INTO RATL_Leaders SELECT DISTINCT c.LeaderType FROM RATL_Numbers n JOIN CivilizationLeaders c ON c.CivilizationType = 'CIVILIZATION_' || n.Country;

-- Navy.sql, if its checkbox is on too: of what it gives single countries, these keep only the general wish for warships.
INSERT INTO Types (Type, Kind) VALUES ('TRAIT_RATL_NAVY_WISH', 'KIND_TRAIT');
INSERT INTO Traits (TraitType, InternalOnly) VALUES ('TRAIT_RATL_NAVY_WISH', 1);
INSERT INTO AiLists (ListType, LeaderType, System) SELECT ListType, 'TRAIT_RATL_NAVY_WISH', System FROM AiLists WHERE ListType = 'RATL_Navy_PseudoYields';
DELETE FROM LeaderTraits WHERE TraitType = 'TRAIT_RATL_NAVY' AND LeaderType IN (SELECT LeaderType FROM CivilizationLeaders WHERE CivilizationType = 'CIVILIZATION_AMERICA');
UPDATE LeaderTraits SET TraitType = 'TRAIT_RATL_NAVY_WISH' WHERE TraitType = 'TRAIT_RATL_NAVY' AND LeaderType IN (SELECT LeaderType FROM RATL_Leaders);

-- The wishes. Relive has wishes of its own for some of these leaders, each in a list only that leader uses. How the game combines two values for the
-- same kind of unit is not documented, so Relive's are taken out for the kinds of unit above, and ours is the only one. A 0 needs no row.
DELETE FROM AiFavoredItems WHERE Item IN (SELECT 'PROMOTION_CLASS_' || Class FROM RATL_Numbers) AND ListType IN (
	SELECT ListType FROM AiLists WHERE System = 'UnitPromotionClasses' AND (
		LeaderType IN (SELECT TraitType FROM LeaderTraits WHERE LeaderType IN (SELECT LeaderType FROM RATL_Leaders))
		OR AgendaType IN (SELECT a.TraitType FROM HistoricalAgendas h JOIN AgendaTraits a ON a.AgendaType = h.AgendaType
			WHERE h.LeaderType IN (SELECT LeaderType FROM RATL_Leaders))));
-- The US: Relive also gives Franklin Roosevelt a general wish for warships of 100, from the first turn. It goes. In its place there is one
-- for every leader, which counts only while the navy is smaller than it should be for the turn, so it can be high. That list belongs to a strategy in Shortages.sql, not to a leader. A strategy cannot carry a wish for one kind of ship: tested with
-- aircraft carriers and 20000, nothing was built, while the same wish in a country's list worked at once.
DELETE FROM AiFavoredItems WHERE ListType = 'Franklin_PseudoYields' AND Item = 'PSEUDOYIELD_UNIT_NAVAL_COMBAT';
INSERT INTO AiListTypes (ListType) VALUES ('RATL_Late_PseudoYields');
INSERT INTO AiLists (ListType, System) VALUES ('RATL_Late_PseudoYields', 'PseudoYields');
INSERT INTO AiFavoredItems (ListType, Item, Favored, Value) VALUES ('RATL_Late_PseudoYields', 'PSEUDOYIELD_UNIT_NAVAL_COMBAT', 1, 800);
INSERT INTO AiListTypes (ListType) SELECT DISTINCT 'RATL_' || Country || '_UnitBuilds' FROM RATL_Numbers;
INSERT INTO AiLists (ListType, LeaderType, System) SELECT DISTINCT 'RATL_' || Country || '_UnitBuilds', 'TRAIT_RATL_' || Country, 'UnitPromotionClasses' FROM RATL_Numbers;
INSERT INTO AiFavoredItems (ListType, Item, Favored, Value)
	SELECT 'RATL_' || Country || '_UnitBuilds', 'PROMOTION_CLASS_' || Class, 1, Wish FROM RATL_Numbers WHERE Wish <> 0;

-- Faster building: one bonus for each unit type a country can build, its own units included. Countries with the same percentage share it.
CREATE TABLE RATL_CountryUnits (Country TEXT, UnitType TEXT, Speed INTEGER, Name TEXT, Condition TEXT, PRIMARY KEY (Country, UnitType));
INSERT INTO RATL_CountryUnits SELECT n.Country, u.UnitType, n.Speed,
	CASE WHEN l.Class IS NULL THEN 'RATL_FAST_' ELSE 'RATL_LATE_' END || n.Speed || '_' || u.UnitType,
	CASE WHEN l.Class IS NULL THEN 'PLAYER_IS_AI' ELSE 'RATL_AI_FROM_TURN_61' END
	FROM RATL_Numbers n JOIN Units u ON u.PromotionClass = 'PROMOTION_CLASS_' || n.Class
	LEFT JOIN RATL_Late l ON l.Country = n.Country AND l.Class = n.Class
	WHERE n.Speed <> 0 AND u.MustPurchase = 0 AND (u.TraitType IS NULL
		OR u.TraitType IN (SELECT TraitType FROM CivilizationTraits WHERE CivilizationType = 'CIVILIZATION_' || n.Country)
		OR u.TraitType IN (SELECT t.TraitType FROM LeaderTraits t JOIN CivilizationLeaders c ON c.LeaderType = t.LeaderType
			WHERE c.CivilizationType = 'CIVILIZATION_' || n.Country));
INSERT INTO Modifiers (ModifierId, ModifierType, OwnerRequirementSetId)
	SELECT DISTINCT Name, 'MODIFIER_PLAYER_UNITS_ADJUST_UNIT_PRODUCTION', Condition FROM RATL_CountryUnits;
INSERT INTO ModifierArguments (ModifierId, Name, Value) SELECT DISTINCT Name, 'UnitType', UnitType FROM RATL_CountryUnits;
INSERT INTO ModifierArguments (ModifierId, Name, Value) SELECT DISTINCT Name, 'Amount', Speed FROM RATL_CountryUnits;
INSERT INTO TraitModifiers (TraitType, ModifierId) SELECT 'TRAIT_RATL_' || Country, Name FROM RATL_CountryUnits;
-- The US played by the computer pays 1 gold a turn less for every unit. It earned less than its army and navy cost, and a computer without money scraps its
-- dearest units: of 28 warships built by turn 60 in a test it still had 6.
INSERT INTO Modifiers (ModifierId, ModifierType, OwnerRequirementSetId) VALUES ('RATL_CHEAPER_UNITS', 'MODIFIER_PLAYER_ADJUST_UNIT_MAINTENANCE_DISCOUNT', 'PLAYER_IS_AI');
INSERT INTO ModifierArguments (ModifierId, Name, Value) VALUES ('RATL_CHEAPER_UNITS', 'Amount', '1');
INSERT INTO TraitModifiers (TraitType, ModifierId) VALUES ('TRAIT_RATL_AMERICA', 'RATL_CHEAPER_UNITS');
DROP TABLE RATL_CountryUnits;
DROP TABLE RATL_Leaders;
DROP TABLE RATL_Late;
DROP TABLE RATL_Numbers;
