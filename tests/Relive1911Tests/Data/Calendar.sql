-- January 1911, one month per turn. 416 turns ends in August 1945.
UPDATE StartEras SET Year = 1911;
DELETE FROM GameSpeed_Turns;
INSERT INTO GameSpeed_Turns (GameSpeedType, MonthIncrement, TurnsPerIncrement)
	SELECT GameSpeedType, 1, 416 FROM GameSpeeds;
