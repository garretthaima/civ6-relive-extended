-- Relive starts every game in 4000 BC and jumps 5850 years on the first turn, so each game shows 1850 whatever its start era.
-- Config.sql chooses the calendar that begins with the start era; these are the real years. Turns stay 291.
UPDATE StartEras SET Year = Year + 5850 WHERE Year < 0;
DELETE FROM GameSpeed_Turns;
-- Two months a turn at every speed: from 1911, World War II begins around turn 169 and the last turn is in 1959.
INSERT INTO GameSpeed_Turns (GameSpeedType, MonthIncrement, TurnsPerIncrement)
	SELECT GameSpeedType, 2, 291 FROM GameSpeeds;

-- The game's shared eras. Relive's limits (World War I 70 to 100 turns, then 40 to 60, 20 to 40 and 20 to 40) let the first one last 100 turns and the
-- fourth 20. With the same number twice the research of the countries does not matter: World War I 70 turns, the Twenties 50, the Depression 35 and
-- Rising Tension 20, so World War II begins on turn 176, in 1940. The later eras stay as they are.
-- These are turns at Standard speed; the game scales them (Online: half). Its 10-turn countdown runs within them and adds nothing.
CREATE TABLE RATL_Eras (Era TEXT PRIMARY KEY, Turns INTEGER);
INSERT INTO RATL_Eras VALUES ('ERA_CLASSICAL', 70), ('ERA_MEDIEVAL', 50), ('ERA_RENAISSANCE', 35), ('ERA_INDUSTRIAL', 20);
UPDATE Eras_XP1 SET
	GameEraMinimumTurns = (SELECT Turns FROM RATL_Eras WHERE Era = EraType),
	GameEraMaximumTurns = (SELECT Turns FROM RATL_Eras WHERE Era = EraType)
	WHERE EraType IN (SELECT Era FROM RATL_Eras);
DROP TABLE RATL_Eras;
