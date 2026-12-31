-- Part of the checkbox "Country bonuses": a wish a computer player has only at times, for example while it is short of something. The game's own "strategies" do this: a
-- strategy is followed while its condition holds (once begun, for 20 turns at least), and its wishes count only then. The condition is in
-- Scripts/ReliveAtlanticShortages.lua; the game's Poland and Viking scenarios use a script the same way. Only computer players have strategies.

-- Submarines: no operation of the computer asks for them and the wish in Countries.sql alone never got one built.
-- The same for land units was tried and left out: the US then ran out of gold and scrapped its destroyers.
INSERT INTO Types (Type, Kind) VALUES ('STRATEGY_RATL_SUBMARINES', 'KIND_VICTORY_STRATEGY');
INSERT INTO Strategies (StrategyType, NumConditionsNeeded) VALUES ('STRATEGY_RATL_SUBMARINES', 1);
INSERT INTO StrategyConditions (StrategyType, ConditionFunction, StringValue, Disqualifier) VALUES
	('STRATEGY_RATL_SUBMARINES', 'Is Not Major',      NULL,                   1),
	('STRATEGY_RATL_SUBMARINES', 'Call Lua Function', 'RATL_NeedsSubmarines', 0);
INSERT INTO AiListTypes (ListType) VALUES ('RATL_Submarine_UnitBuilds');
INSERT INTO AiLists (ListType, System) VALUES ('RATL_Submarine_UnitBuilds', 'UnitPromotionClasses');
INSERT INTO Strategy_Priorities (StrategyType, ListType) VALUES ('STRATEGY_RATL_SUBMARINES', 'RATL_Submarine_UnitBuilds');
INSERT INTO AiFavoredItems (ListType, Item, Favored, Value) VALUES ('RATL_Submarine_UnitBuilds', 'PROMOTION_CLASS_SUBMARINE', 1, 300);

-- The US wants ships while it has fewer than it should for the turn (ReliveAtlanticShortages.lua). How much is in Countries.sql.
INSERT INTO Types (Type, Kind) VALUES ('STRATEGY_RATL_LATE_SHIPS', 'KIND_VICTORY_STRATEGY');
INSERT INTO Strategies (StrategyType, NumConditionsNeeded) VALUES ('STRATEGY_RATL_LATE_SHIPS', 1);
INSERT INTO StrategyConditions (StrategyType, ConditionFunction, StringValue, Disqualifier) VALUES
	('STRATEGY_RATL_LATE_SHIPS', 'Is Not Major',      NULL,              1),
	('STRATEGY_RATL_LATE_SHIPS', 'Call Lua Function', 'RATL_WantsShips', 0);
INSERT INTO Strategy_Priorities (StrategyType, ListType) VALUES ('STRATEGY_RATL_LATE_SHIPS', 'RATL_Late_PseudoYields');
