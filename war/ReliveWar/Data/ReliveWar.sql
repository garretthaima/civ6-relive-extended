-- A war between two countries ends in a peace conference, so the game's own peace goes away. Wars with city-states keep it.
-- NeverMakePeaceWith alone does not stop a player: the computer still says yes to a peace deal (seen in Civ 6).
DELETE FROM DiplomaticStateActions WHERE StateType = 'DIPLO_STATE_WAR' AND DiplomaticActionType = 'DIPLOACTION_MAKE_PEACE';
-- The button on the leader screen stays, but only says where peace is made: without any button the game leaves the whole panel empty.
UPDATE DiplomacySelections SET Key = 'CHOICE_RWAR_PEACE', Text = 'LOC_RWAR_PEACE' WHERE Key = 'CHOICE_MAKE_PEACE';
