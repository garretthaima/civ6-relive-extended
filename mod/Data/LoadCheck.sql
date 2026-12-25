-- Markers only; no game rule reads them. Each counts rows another mod must already have added.
INSERT INTO GlobalParameters (Name, Value) VALUES ('R1911_VERSION', '1');
INSERT INTO GlobalParameters (Name, Value)
  SELECT 'R1911_SEES_RELIVE', COUNT(*) FROM Civilizations WHERE CivilizationType = 'CIVILIZATION_RWW_AUSTRIA_HUNGARY';
INSERT INTO GlobalParameters (Name, Value)
  SELECT 'R1911_SEES_YNAMP', COUNT(*) FROM StartPosition WHERE MapName = 'GreatestEarthMap';
