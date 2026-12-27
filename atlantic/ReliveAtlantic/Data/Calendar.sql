-- Relive starts every game in 4000 BC and jumps 5850 years on the first turn, so each game shows 1850 whatever its start era.
-- Config.sql chooses the calendar that begins with the start era; these are the real years. Turns stay 291.
UPDATE StartEras SET Year = Year + 5850 WHERE Year < 0;
DELETE FROM GameSpeed_Turns;
-- Two months a turn at every speed: from 1911, World War II begins around turn 169 and the last turn is in 1959.
INSERT INTO GameSpeed_Turns (GameSpeedType, MonthIncrement, TurnsPerIncrement)
	SELECT GameSpeedType, 2, 291 FROM GameSpeeds;
