-- Everything YnAMP knows about its Europe map, moved 45 tiles east.
INSERT INTO StartPosition (MapName, Civilization, Leader, DisabledByCivilization, DisabledByLeader, AlternateStart, X, Y)
	SELECT 'ReliveAtlantic', Civilization, Leader, DisabledByCivilization, DisabledByLeader, AlternateStart, X + 45, Y FROM StartPosition WHERE MapName = 'PlayEuropeAgain';
INSERT INTO CityMap (MapName, Civilization, CityLocaleName, X, Y, Area)
	SELECT 'ReliveAtlantic', Civilization, CityLocaleName, X + 45, Y, Area FROM CityMap WHERE MapName = 'PlayEuropeAgain';
INSERT INTO NaturalWonderPosition (MapName, FeatureType, TerrainType, X, Y)
	SELECT 'ReliveAtlantic', FeatureType, TerrainType, X + 45, Y FROM NaturalWonderPosition WHERE MapName = 'PlayEuropeAgain';
INSERT INTO ExtraPlacement (MapName, X, Y, ConfigurationId, ConfigurationValue, RuleSet, Civilization, TerrainType, FeatureType, ResourceType, DisabledByFeature, Elevation, Quantity)
	SELECT 'ReliveAtlantic', X + 45, Y, ConfigurationId, ConfigurationValue, RuleSet, Civilization, TerrainType, FeatureType, ResourceType, DisabledByFeature, Elevation, Quantity FROM ExtraPlacement WHERE MapName = 'PlayEuropeAgain';

-- Relive's countries and city-states. X counts from the west edge of the whole map.
CREATE TABLE ReliveAtlanticStarts (Civilization TEXT PRIMARY KEY, X INT, Y INT);
INSERT INTO ReliveAtlanticStarts VALUES
	-- North America
	('CIVILIZATION_AMERICA', 17, 35),                -- Washington
	('CIVILIZATION_RWW_CONFEDERATE_STATES', 7, 22),  -- Montgomery
	('CIVILIZATION_CANADA', 20, 48),                 -- Ottawa
	('CIVILIZATION_CUBA', 11, 6),
	('CIVILIZATION_RWW_LABRADOR', 35, 63),
	('CIVILIZATION_RWW_CREE', 18, 61),
	('CIVILIZATION_GREENLAND', 38, 91),
	-- Europe, major countries YnAMP does not know
	('CIVILIZATION_RWW_AUSTRIA_HUNGARY', 95, 46),    -- Vienna
	('CIVILIZATION_RWW_AUSTRIA', 95, 46),
	('CIVILIZATION_RWW_POLAND', 104, 54),            -- Warsaw
	('CIVILIZATION_NORWAY', 92, 73),                 -- Oslo
	('CIVILIZATION_RWW_FINLAND', 106, 75),           -- north of Helsinki, which is too close to Tallinn
	('CIVILIZATION_RWW_USSR', 123, 62),              -- Moscow
	('CIVILIZATION_RWW_VICHY_FRANCE', 76, 46),       -- Vichy
	('CIVILIZATION_RWW_FREE_FRANCE', 69, 27),        -- Algiers
	('CIVILIZATION_RWW_NATIONALIST_SPAIN', 65, 43),  -- Burgos
	('CIVILIZATION_RWW_SPAIN_REPUBLIC', 68, 36),     -- Valencia
	-- City-states. Relive wants cities 5 tiles apart, so some stand a little off their real place.
	('CIVILIZATION_ICELAND', 54, 88), ('CIVILIZATION_IRELAND', 66, 66), ('CIVILIZATION_LISBON', 55, 37),
	('CIVILIZATION_MOROCCO', 56, 25), ('CIVILIZATION_RWW_RIF', 62, 26), ('CIVILIZATION_ANDORRA', 72, 40),
	('CIVILIZATION_BRUSSELS', 78, 57), ('CIVILIZATION_LUX', 82, 49), ('CIVILIZATION_GENEVA', 79, 46), ('CIVILIZATION_MONACO', 81, 41), ('CIVILIZATION_LIECH', 86, 46),
	('CIVILIZATION_DENMARK', 93, 65), ('CIVILIZATION_RWW_SWEDEN', 100, 72), ('CIVILIZATION_DANZIG', 99, 60),
	('CIVILIZATION_CZECH', 94, 51), ('CIVILIZATION_CROATIA', 94, 40), ('CIVILIZATION_VATICAN', 92, 31),
	('CIVILIZATION_SAN_MARINO', 89, 39), ('CIVILIZATION_YUGOS', 98, 39), ('CIVILIZATION_SERBIA', 102, 37),
	('CIVILIZATION_MONTENEGRO', 99, 34), ('CIVILIZATION_RWW_ALBANIA', 99, 29), ('CIVILIZATION_ROMANIA', 110, 39),
	('CIVILIZATION_PRESLAV', 107, 36),
	('CIVILIZATION_CRETE', 107, 18), ('CIVILIZATION_ESTONIA', 106, 70), ('CIVILIZATION_LATVIA', 105, 65),
	('CIVILIZATION_UKRAINE', 117, 51), ('CIVILIZATION_KUBAN', 129, 43), ('CIVILIZATION_RWW_GEORGIA', 138, 38),
	('CIVILIZATION_AZER', 146, 37), ('CIVILIZATION_RWW_EGYPT', 118, 7), ('CIVILIZATION_LEBANON', 127, 18),
	('CIVILIZATION_IRAQ', 144, 18), ('CIVILIZATION_IRAN', 150, 24), ('CIVILIZATION_SSPERSIA', 150, 24),
	('CIVILIZATION_HAIL', 140, 6), ('CIVILIZATION_SAUDI', 149, 2);
DELETE FROM StartPosition WHERE MapName = 'ReliveAtlantic' AND Civilization IN (SELECT Civilization FROM ReliveAtlanticStarts);
INSERT INTO StartPosition (MapName, Civilization, X, Y) SELECT 'ReliveAtlantic', Civilization, X, Y FROM ReliveAtlanticStarts;
DROP TABLE ReliveAtlanticStarts;
-- YnAMP drops a start that is under 5 tiles from an earlier one, tries that country's next row, and otherwise puts it
-- on any good land. When Vichy plays, Geneva and Luxembourg use these second spots (Geneva and Strasbourg).
UPDATE StartPosition SET DisabledByCivilization = 'CIVILIZATION_RWW_VICHY_FRANCE' WHERE MapName = 'ReliveAtlantic' AND Civilization IN ('CIVILIZATION_LUX', 'CIVILIZATION_GENEVA');
INSERT INTO StartPosition (MapName, Civilization, X, Y) VALUES
	('ReliveAtlantic', 'CIVILIZATION_GENEVA', 81, 46), ('ReliveAtlantic', 'CIVILIZATION_LUX', 83, 51);

-- Names for cities settled in North America.
INSERT INTO CityMap (MapName, CityLocaleName, X, Y, Area) VALUES
	('ReliveAtlantic', 'Washington', 18, 35, 2),
	('ReliveAtlantic', 'New York', 21, 39, 2),
	('ReliveAtlantic', 'Boston', 25, 42, 2),
	('ReliveAtlantic', 'Philadelphia', 20, 37, 2),
	('ReliveAtlantic', 'Pittsburgh', 14, 38, 2),
	('ReliveAtlantic', 'Buffalo', 16, 43, 2),
	('ReliveAtlantic', 'Cleveland', 12, 40, 2),
	('ReliveAtlantic', 'Detroit', 10, 42, 2),
	('ReliveAtlantic', 'Chicago', 5, 41, 2),
	('ReliveAtlantic', 'Milwaukee', 4, 43, 2),
	('ReliveAtlantic', 'Indianapolis', 7, 37, 2),
	('ReliveAtlantic', 'Cincinnati', 9, 35, 2),
	('ReliveAtlantic', 'St. Louis', 2, 35, 2),
	('ReliveAtlantic', 'Memphis', 2, 28, 2),
	('ReliveAtlantic', 'Nashville', 6, 30, 2),
	('ReliveAtlantic', 'Atlanta', 9, 25, 2),
	('ReliveAtlantic', 'Birmingham', 6, 25, 2),
	('ReliveAtlantic', 'Montgomery', 7, 22, 2),
	('ReliveAtlantic', 'Mobile', 5, 20, 2),
	('ReliveAtlantic', 'New Orleans', 2, 18, 2),
	('ReliveAtlantic', 'Jacksonville', 12, 18, 2),
	('ReliveAtlantic', 'Tampa', 12, 14, 2),
	('ReliveAtlantic', 'Miami', 14, 10, 2),
	('ReliveAtlantic', 'Savannah', 13, 22, 2),
	('ReliveAtlantic', 'Charleston', 14, 24, 2),
	('ReliveAtlantic', 'Raleigh', 16, 29, 2),
	('ReliveAtlantic', 'Richmond', 17, 32, 2),
	('ReliveAtlantic', 'Portland', 26, 45, 2),
	('ReliveAtlantic', 'Bangor', 28, 47, 2),
	('ReliveAtlantic', 'Ottawa', 20, 48, 2),
	('ReliveAtlantic', 'Montreal', 22, 48, 2),
	('ReliveAtlantic', 'Quebec', 25, 51, 2),
	('ReliveAtlantic', 'Toronto', 15, 45, 2),
	('ReliveAtlantic', 'Sudbury', 13, 51, 2),
	('ReliveAtlantic', 'Thunder Bay', 3, 54, 2),
	('ReliveAtlantic', 'Halifax', 32, 47, 2),
	('ReliveAtlantic', 'Saint John', 30, 48, 2),
	('ReliveAtlantic', 'St. John''s', 41, 52, 2),
	('ReliveAtlantic', 'Goose Bay', 35, 63, 2),
	('ReliveAtlantic', 'Havana', 12, 7, 2);

-- All of the above counts on the full 153x98 map. The game's map is 148x92 and starts at row 4.
DELETE FROM StartPosition WHERE MapName = 'ReliveAtlantic' AND (X >= 148 OR Y < 4 OR Y >= 96);
UPDATE StartPosition SET Y = Y - 4 WHERE MapName = 'ReliveAtlantic';
DELETE FROM CityMap WHERE MapName = 'ReliveAtlantic' AND (X >= 148 OR Y < 4 OR Y >= 96);
UPDATE CityMap SET Y = Y - 4 WHERE MapName = 'ReliveAtlantic';
DELETE FROM NaturalWonderPosition WHERE MapName = 'ReliveAtlantic' AND (X >= 148 OR Y < 4 OR Y >= 96);
UPDATE NaturalWonderPosition SET Y = Y - 4 WHERE MapName = 'ReliveAtlantic';
DELETE FROM ExtraPlacement WHERE MapName = 'ReliveAtlantic' AND (X >= 148 OR Y < 4 OR Y >= 96);
UPDATE ExtraPlacement SET Y = Y - 4 WHERE MapName = 'ReliveAtlantic';
