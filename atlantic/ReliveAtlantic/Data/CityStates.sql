-- Only on this map: only these 34 city-states stay in the game's data. The game draws the number asked for from all it knows, also from some
-- that the setup list does not show, and YnAMP then removes every one without a place on the map: of 12 only about half were left.
-- Taken out the way Relive itself takes out the base game's city-states. Config.sql has the same list for the setup screen.
CREATE TABLE RATL_CityStates (Civ TEXT PRIMARY KEY);
INSERT INTO RATL_CityStates VALUES
	('CIVILIZATION_RWW_ALBANIA'), ('CIVILIZATION_ANDORRA'), ('CIVILIZATION_AZER'), ('CIVILIZATION_CRETE'),
	('CIVILIZATION_RWW_CREE'), ('CIVILIZATION_CUBA'), ('CIVILIZATION_CZECH'), ('CIVILIZATION_DANZIG'),
	('CIVILIZATION_DENMARK'), ('CIVILIZATION_RWW_EGYPT'), ('CIVILIZATION_ESTONIA'), ('CIVILIZATION_RWW_GEORGIA'),
	('CIVILIZATION_GREENLAND'), ('CIVILIZATION_HAIL'), ('CIVILIZATION_ICELAND'), ('CIVILIZATION_IRAQ'),
	('CIVILIZATION_IRELAND'), ('CIVILIZATION_KUBAN'), ('CIVILIZATION_RWW_LABRADOR'), ('CIVILIZATION_LATVIA'),
	('CIVILIZATION_LEBANON'), ('CIVILIZATION_LIECH'), ('CIVILIZATION_LUX'), ('CIVILIZATION_MONACO'),
	('CIVILIZATION_MONTENEGRO'), ('CIVILIZATION_MOROCCO'), ('CIVILIZATION_RWW_RIF'), ('CIVILIZATION_ROMANIA'),
	('CIVILIZATION_SAN_MARINO'), ('CIVILIZATION_SERBIA'), ('CIVILIZATION_RWW_SWEDEN'), ('CIVILIZATION_UKRAINE'),
	('CIVILIZATION_VATICAN'), ('CIVILIZATION_YUGOS');
DELETE FROM Types WHERE Type IN (SELECT l.LeaderType FROM CivilizationLeaders l JOIN Civilizations c ON c.CivilizationType = l.CivilizationType
	WHERE c.StartingCivilizationLevelType = 'CIVILIZATION_LEVEL_CITY_STATE' AND c.CivilizationType NOT IN (SELECT Civ FROM RATL_CityStates));
DELETE FROM Types WHERE Type IN (SELECT CivilizationType FROM Civilizations
	WHERE StartingCivilizationLevelType = 'CIVILIZATION_LEVEL_CITY_STATE' AND CivilizationType NOT IN (SELECT Civ FROM RATL_CityStates));
DROP TABLE RATL_CityStates;
