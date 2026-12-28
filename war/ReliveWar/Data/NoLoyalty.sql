-- Only loaded with the checkbox "War: no loyalty" on. ReliveWar.lua still fills every city up each turn, for sudden losses (spies, pillaging).
-- Cities no longer press on each other. This goes for free cities and city-states too: a free city stays free until somebody takes it.
UPDATE GlobalParameters SET Value = '0' WHERE Name = 'LOYALTY_PER_TURN_FROM_NEARBY_CITIZEN_PRESSURE_MAX_LOYALTY';
-- Everything else that takes loyalty (hunger, occupation, religion, policies, the World Congress) adds up to about 30 a turn, so +50 keeps every country's cities rising.
-- The trait belongs to every playable country, not to city-states or free cities.
INSERT INTO Modifiers (ModifierId, ModifierType) VALUES ('RWAR_NO_LOYALTY', 'MODIFIER_PLAYER_CITIES_ADJUST_IDENTITY_PER_TURN');
INSERT INTO ModifierArguments (ModifierId, Name, Value) VALUES ('RWAR_NO_LOYALTY', 'Amount', '50');
INSERT INTO TraitModifiers (TraitType, ModifierId) VALUES ('TRAIT_LEADER_MAJOR_CIV', 'RWAR_NO_LOYALTY');
