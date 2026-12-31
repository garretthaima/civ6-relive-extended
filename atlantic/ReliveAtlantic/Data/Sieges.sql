-- Taking cities, for every player and always on for this map. In two test games of 250 turns no country ever took a city from another one.

-- 1. Which units the computer wants together before it sets out against a city with walls. Relive asks for an anti-tank unit in every such army. Hardly anyone
--    owns one before the 1940s (none of the twelve countries at turns 60, 120 and 185 but two), so nearly every attack was given up at once. The game itself
--    asks for none. The gun that breaks walls stays a must. Four fighting units instead of five.
UPDATE OpTeamRequirements SET MinNumber = 0 WHERE TeamName = 'City Attack Force' AND AiType = 'UNITTYPE_ANTI_CAVALRY';
UPDATE OpTeamRequirements SET MinNumber = 4 WHERE TeamName = 'City Attack Force' AND AiType = 'UNITAI_COMBAT';
-- Relive also lets two planes and two ships fill the places of soldiers. An army of three fighters on far airfields, two destroyers and one gun counted as
-- ready and never moved. As in the game itself: none of them in the land army, and one bomber at most. Ships have a team of their own, planes fly anyway.
UPDATE OpTeamRequirements SET MaxNumber = 0 WHERE TeamName IN ('City Attack Force', 'Simple City Attack Force') AND AiType IN ('UNITTYPE_AIR', 'UNITTYPE_NAVAL');
UPDATE OpTeamRequirements SET MaxNumber = 1 WHERE TeamName = 'City Attack Force' AND AiType = 'UNITTYPE_AIR_SIEGE';
-- The computer also sets out with less of a lead in strength: 1 instead of 1.5 before a war, 0.5 instead of 1 during one.
UPDATE AiOperationTeams SET InitialStrengthAdvantage = 1 WHERE TeamName = 'City Attack Force' AND OperationName = 'Attack Walled City';
UPDATE AiOperationTeams SET InitialStrengthAdvantage = 0.5 WHERE TeamName = 'City Attack Force' AND OperationName = 'Wartime Attack Walled City';
-- Against a city on the coast ships go along. Their share has to be 20, and it goes from 0 to 1: the same slip as in Navy.sql. The game itself has 1.
UPDATE OpTeamRequirements SET MinPercentage = 1 WHERE TeamName = 'City Naval Attack Force' AND AiType = 'UNITTYPE_NAVAL';
-- Three howitzers that Relive forgot to mark as siege guns, two of them the main guns of the Soviet Union.
INSERT OR IGNORE INTO UnitAiInfos (UnitType, AiType)
	SELECT u.UnitType, t.AiType FROM Units u, (SELECT 'UNITTYPE_SIEGE' AS AiType UNION SELECT 'UNITTYPE_SIEGE_ALL') t
	WHERE u.UnitType IN ('UNIT_107M1910', 'UNIT_ZIS3', 'UNIT_FIELD7636');

-- 2. Coastal guns reach 2 tiles like every other fort, not 3.
UPDATE Districts_XP2 SET AttackRange = 2 WHERE DistrictType = 'DISTRICT_COASTAL_DEFENSE';

-- 3. Late cities are less of a fortress: the Military Base gives +10 instead of +20, City Defense III +15 and +15 instead of +25 and +25, and Coastal
--    Infrastructure II no longer adds a second City Defense II. The texts are in Config/SiegesText.xml.
UPDATE Buildings SET OuterDefenseStrength = 10 WHERE BuildingType = 'BUILDING_STAR_FORT';
UPDATE ModifierArguments SET Value = '15' WHERE Name = 'Amount' AND ModifierId IN ('CITY_DEFENSE_III_OUTERDEFENSE', 'CITY_DEFENSE_III_RANGEDSTRIKE');
DELETE FROM PolicyModifiers WHERE PolicyType = 'POLICY_COASTAL_DEFENSE_INFRASTRUCTURE_II' AND ModifierId IN ('CITY_DEFENSE_II_OUTERDEFENSE', 'CITY_DEFENSE_II_RANGEDSTRIKE');

-- 4. Minelayers: the computer took them for builders and ordered one for every improvement a city could use. 111 of them stood idle at the end of a test game.
--    This table is only for the computer: people build and use them as before.
DELETE FROM UnitAiInfos WHERE UnitType = 'UNIT_MINELAYER' AND AiType = 'UNITAI_BUILD';

-- 5. Walls and coastal guns were too strong for the ships and guns of their time. At turn 200 of a test game a battleship of 80 did 6 damage a shot to a big
--    city and 1 to the best defended ones. Relive gives a city 3 to 8 strength for every district and counts the buildings of the coastal guns twice, for the
--    city and for the guns. Now a district gives 1, a fort 2, and those buildings half. Big cities fall from 114 to 93 on average, coastal guns from 120 to 92.
UPDATE Districts SET CityStrengthModifier = CASE WHEN CityStrengthModifier >= 5 THEN 2 ELSE 1 END WHERE CityStrengthModifier > 0;
UPDATE Buildings SET OuterDefenseStrength = OuterDefenseStrength / 2, DefenseModifier = DefenseModifier / 2
	WHERE PrereqDistrict = 'DISTRICT_COASTAL_DEFENSE' AND OuterDefenseStrength > 0;
-- A city with coastal guns shoots with 10 less strength: its best gun sank a cruiser without oil in one shot.
INSERT INTO Modifiers (ModifierId, ModifierType) VALUES ('RATL_COASTAL_GUNS_WEAKER', 'MODIFIER_RWW_SINGLE_CITY_ADJUST_RANGED_STRIKE');
INSERT INTO ModifierArguments (ModifierId, Name, Value) VALUES ('RATL_COASTAL_GUNS_WEAKER', 'Amount', '-10');
INSERT INTO DistrictModifiers (DistrictType, ModifierId) VALUES ('DISTRICT_COASTAL_DEFENSE', 'RATL_COASTAL_GUNS_WEAKER');

-- Combat Engineers stay a tool for people. Computer players never build them because of their two road charges. Without the charges they built 59 in nine turns,
-- and armies that were given some never brought one next to a city in 18 turns.
