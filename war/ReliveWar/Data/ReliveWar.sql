-- A war ends in a peace conference: the game's own peace only becomes possible after this many turns. The scripts' own peace is not held up by it.
UPDATE GlobalParameters SET Value = '500' WHERE Name = 'DIPLOMACY_WAR_MIN_TURNS';
