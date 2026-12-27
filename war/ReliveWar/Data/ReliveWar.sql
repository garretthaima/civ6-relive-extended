-- A war between two countries ends in a peace conference, so the game's own peace goes away. Wars with city-states keep it.
-- NeverMakePeaceWith alone does not stop a player: the computer still says yes to a peace deal (seen in Civ 6).
DELETE FROM DiplomaticStateActions WHERE StateType = 'DIPLO_STATE_WAR' AND DiplomaticActionType = 'DIPLOACTION_MAKE_PEACE';
-- The button on the leader screen stays, but only says where peace is made: without any button the game leaves the whole panel empty.
UPDATE DiplomacySelections SET Key = 'CHOICE_RWAR_PEACE', Text = 'LOC_RWAR_PEACE' WHERE Key = 'CHOICE_MAKE_PEACE';

-- "Push for victory": +2 strength (also written in ReliveWarHome.lua, for the screen). Every fighting unit may have the ability; it does nothing until the script switches it on.
INSERT INTO Types (Type, Kind) VALUES ('ABILITY_RWAR_PUSH', 'KIND_ABILITY');
INSERT INTO Tags (Tag, Vocabulary) VALUES ('CLASS_RWAR_FIGHTER', 'ABILITY_CLASS');
INSERT INTO TypeTags (Type, Tag) VALUES ('ABILITY_RWAR_PUSH', 'CLASS_RWAR_FIGHTER');
INSERT INTO TypeTags (Type, Tag) SELECT UnitType, 'CLASS_RWAR_FIGHTER' FROM Units WHERE Combat > 0;
INSERT INTO UnitAbilities (UnitAbilityType, Name, Description, Inactive) VALUES ('ABILITY_RWAR_PUSH', 'LOC_RWAR_PUSH_NAME', 'LOC_RWAR_PUSH_DESC', 1);
INSERT INTO Modifiers (ModifierId, ModifierType) VALUES ('RWAR_PUSH_STRENGTH', 'MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH');
INSERT INTO ModifierArguments (ModifierId, Name, Value) VALUES ('RWAR_PUSH_STRENGTH', 'Amount', '2');
INSERT INTO ModifierStrings (ModifierId, Context, Text) VALUES ('RWAR_PUSH_STRENGTH', 'Preview', 'LOC_RWAR_PUSH_PREVIEW');
INSERT INTO UnitAbilityModifiers (UnitAbilityType, ModifierId) VALUES ('ABILITY_RWAR_PUSH', 'RWAR_PUSH_STRENGTH');
