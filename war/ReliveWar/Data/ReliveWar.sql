-- A war between two countries ends in a peace conference, so the game's own "Make Peace" goes away. Wars with city-states keep it.
-- NeverMakePeaceWith alone does not stop a player: the computer still says yes to a peace deal (seen in Civ 6).
DELETE FROM DiplomaticStateActions WHERE StateType = 'DIPLO_STATE_WAR' AND DiplomaticActionType IN ('DIPLOACTION_MAKE_PEACE', 'DIPLOACTION_PROPOSE_PEACE_DEAL');
