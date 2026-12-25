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
