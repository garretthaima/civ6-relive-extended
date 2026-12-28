-- Five checkboxes in Advanced Setup, all on by default. In the group 'Game', so that the .modinfo can read them too.
INSERT OR REPLACE INTO Parameters (ParameterId, Name, Description, Domain, DefaultValue, ConfigurationGroup, ConfigurationId, GroupId, SortIndex) VALUES
	('ReliveWarCrisis', 'LOC_RWAR_CRISIS_NAME', 'LOC_RWAR_CRISIS_DESC', 'bool', 1, 'Game', 'RWAR_CRISIS', 'AdvancedOptions', 3001),
	('ReliveWarHome', 'LOC_RWAR_HOME_NAME', 'LOC_RWAR_HOME_DESC', 'bool', 1, 'Game', 'RWAR_HOME', 'AdvancedOptions', 3002),
	('ReliveWarAmbition', 'LOC_RWAR_AMBITION_NAME', 'LOC_RWAR_AMBITION_DESC', 'bool', 1, 'Game', 'RWAR_AMBITION', 'AdvancedOptions', 3003),
	('ReliveWarRevenge', 'LOC_RWAR_REVENGE_NAME', 'LOC_RWAR_REVENGE_DESC', 'bool', 1, 'Game', 'RWAR_REVENGE', 'AdvancedOptions', 3004),
	('ReliveWarNoLoyalty', 'LOC_RWAR_NOLOYALTY_NAME', 'LOC_RWAR_NOLOYALTY_DESC', 'bool', 1, 'Game', 'RWAR_NOLOYALTY', 'AdvancedOptions', 3005);
