-- Same setup options as YnAMP's "Play Europe Again", read from the installed YnAMP.
INSERT OR REPLACE INTO Maps (File, Name, Description, SortIndex)
	VALUES ('ReliveAtlantic.lua', 'LOC_RELIVE_ATLANTIC_NAME', 'LOC_RELIVE_ATLANTIC_DESC', 1);

INSERT OR REPLACE INTO Parameters (Key1, Key2, ParameterId, Name, Description, Domain, Hash, Array, DefaultValue, ConfigurationGroup, ConfigurationId, GroupId, Visible, ReadOnly, SortIndex)
	SELECT Key1, 'ReliveAtlantic.lua', REPLACE(ParameterId, 'PlayEuropeAgain', 'ReliveAtlantic'), Name, Description, Domain, Hash, Array,
		CASE ParameterId
			WHEN 'PlayEuropeAgainName' THEN 'ReliveAtlantic'
			-- Places every resource by the game's rules. The Europe map's own list has none of Relive's.
			WHEN 'ResourcesPlacement' THEN 'PLACEMENT_DEFAULT'
			ELSE DefaultValue END,
		ConfigurationGroup, ConfigurationId, GroupId, Visible, ReadOnly, SortIndex
	FROM Parameters WHERE Key1 = 'Map' AND Key2 = 'PlayEuropeAgain.lua';

-- Our own six checkboxes in Advanced Setup, all on by default.
INSERT OR REPLACE INTO Parameters (Key1, Key2, ParameterId, Name, Description, Domain, DefaultValue, ConfigurationGroup, ConfigurationId, GroupId, SortIndex) VALUES
	('Map', 'ReliveAtlantic.lua', 'ReliveAtlanticReveal', 'LOC_RELIVE_ATLANTIC_REVEAL_NAME', 'LOC_RELIVE_ATLANTIC_REVEAL_DESC', 'bool', 1, 'Map', 'ReliveAtlanticReveal', 'MapOptions', 40),
	('Map', 'ReliveAtlantic.lua', 'ReliveAtlanticResources', 'LOC_RELIVE_ATLANTIC_RESOURCES_NAME', 'LOC_RELIVE_ATLANTIC_RESOURCES_DESC', 'bool', 1, 'Map', 'ReliveAtlanticResources', 'MapOptions', 41),
	-- In the group 'Game', like the game's own modes: the .modinfo reads it to decide whether to load Leanings.sql.
	('Map', 'ReliveAtlantic.lua', 'ReliveAtlanticLeanings', 'LOC_RELIVE_ATLANTIC_LEANINGS_NAME', 'LOC_RELIVE_ATLANTIC_LEANINGS_DESC', 'bool', 1, 'Game', 'RELIVE_ATLANTIC_LEANINGS', 'MapOptions', 42),
	('Map', 'ReliveAtlantic.lua', 'ReliveAtlanticEntry', 'LOC_RELIVE_ATLANTIC_ENTRY_NAME', 'LOC_RELIVE_ATLANTIC_ENTRY_DESC', 'bool', 1, 'Map', 'ReliveAtlanticEntry', 'MapOptions', 43),
	-- Also in 'Game': it decides whether Rivals.sql loads.
	('Map', 'ReliveAtlantic.lua', 'ReliveAtlanticCities', 'LOC_RELIVE_ATLANTIC_CITIES_NAME', 'LOC_RELIVE_ATLANTIC_CITIES_DESC', 'bool', 1, 'Game', 'RELIVE_ATLANTIC_CITIES', 'MapOptions', 44),
	-- Also in 'Game': it decides whether Navy.sql loads.
	('Map', 'ReliveAtlantic.lua', 'ReliveAtlanticNavy', 'LOC_RELIVE_ATLANTIC_NAVY_NAME', 'LOC_RELIVE_ATLANTIC_NAVY_DESC', 'bool', 1, 'Game', 'RELIVE_ATLANTIC_NAVY', 'MapOptions', 46);

-- The calendar that begins with the start era, the way the official Australia scenario does it.
INSERT INTO DomainValues (Domain, Value, Name, Description, SortIndex)
	VALUES ('ReliveAtlanticCalendar', 'CALENDAR_STANDARD_FROM_START_ERA', 'LOC_EMPTY', 'LOC_EMPTY', 1);
INSERT INTO MapDomainOverrides (Map, ParameterId, Domain) VALUES ('ReliveAtlantic.lua', 'GameCalendar', 'ReliveAtlanticCalendar');
-- Hidden and always on: tells the .modinfo that this map is played, so that Calendar.sql loads.
INSERT OR REPLACE INTO Parameters (Key1, Key2, ParameterId, Name, Description, Domain, DefaultValue, ConfigurationGroup, ConfigurationId, GroupId, Visible, SortIndex)
	VALUES ('Map', 'ReliveAtlantic.lua', 'ReliveAtlanticCalendar', 'LOC_EMPTY', 'LOC_EMPTY', 'bool', 1, 'Game', 'RELIVE_ATLANTIC_CALENDAR', 'MapOptions', 0, 45);

-- The setup list shows only city-states that have a place on this map, as on the official maps of the real world. The same 34 as in Data/CityStates.sql.
INSERT INTO MapSupportedValues (Map, Domain, Value) SELECT 'ReliveAtlantic.lua', 'Expansion2CityStates', CivilizationType FROM CityStates
	WHERE Domain = 'Expansion2CityStates' AND CivilizationType IN (
	'CIVILIZATION_RWW_ALBANIA', 'CIVILIZATION_ANDORRA', 'CIVILIZATION_AZER', 'CIVILIZATION_CRETE', 'CIVILIZATION_RWW_CREE',
	'CIVILIZATION_CUBA', 'CIVILIZATION_CZECH', 'CIVILIZATION_DANZIG', 'CIVILIZATION_DENMARK', 'CIVILIZATION_RWW_EGYPT',
	'CIVILIZATION_ESTONIA', 'CIVILIZATION_RWW_GEORGIA', 'CIVILIZATION_GREENLAND', 'CIVILIZATION_HAIL', 'CIVILIZATION_ICELAND',
	'CIVILIZATION_IRAQ', 'CIVILIZATION_IRELAND', 'CIVILIZATION_KUBAN', 'CIVILIZATION_RWW_LABRADOR', 'CIVILIZATION_LATVIA',
	'CIVILIZATION_LEBANON', 'CIVILIZATION_LIECH', 'CIVILIZATION_LUX', 'CIVILIZATION_MONACO', 'CIVILIZATION_MONTENEGRO',
	'CIVILIZATION_MOROCCO', 'CIVILIZATION_RWW_RIF', 'CIVILIZATION_ROMANIA', 'CIVILIZATION_SAN_MARINO', 'CIVILIZATION_SERBIA',
	'CIVILIZATION_RWW_SWEDEN', 'CIVILIZATION_UKRAINE', 'CIVILIZATION_VATICAN', 'CIVILIZATION_YUGOS');
