-- Testing only. On the second turn two wars start, each with a strong army beside the nearest enemy city, so that Relive War has something to count.
local WARS = { { "CIVILIZATION_GERMANY", "CIVILIZATION_RWW_POLAND" }, { "CIVILIZATION_ROME", "CIVILIZATION_RWW_AUSTRIA_HUNGARY" } }
local ARMY = { "UNIT_HEAVY_TANK", "UNIT_HEAVY_TANK", "UNIT_HEAVY_TANK", "UNIT_HEAVY_TANK" }
local function Log(...) print("RWAR_PLAY|" .. Game.GetCurrentGameTurn() .. "|" .. table.concat({ ... }, "|")) end
local function Find(civ) for _, p in ipairs(PlayerManager.GetAliveMajorIDs()) do if PlayerConfigurations[p]:GetCivilizationTypeName() == civ then return p end end end
local function Nearest(a, b)
	local best
	for _, x in Players[a]:GetCities():Members() do for _, y in Players[b]:GetCities():Members() do
		local d = Map.GetPlotDistance(x:GetX(), x:GetY(), y:GetX(), y:GetY())
		if not best or d < best.d then best = { d = d, x = y:GetX(), y = y:GetY() } end
	end end
	return best
end
local function Begin()
	for _, w in ipairs(WARS) do
		local a, b = Find(w[1]), Find(w[2])
		local c = a and b and Nearest(a, b)
		if not c then Log("NO WAR", w[1], w[2]) else
			Players[a]:GetDiplomacy():DeclareWarOn(b, WarTypes.FORMAL_WAR, true)
			for _, kind in ipairs(ARMY) do UnitManager.InitUnitValidAdjacentHex(a, kind, c.x, c.y, 1) end
			Log("WAR", w[1], w[2], "army at " .. c.x .. ":" .. c.y, "at war " .. tostring(Players[a]:GetDiplomacy():IsAtWarWith(b)))
		end
	end
end
GameEvents.OnGameTurnStarted.Add(function(turn)
	local n = turn - GameConfiguration.GetStartTurn()
	if n ~= 1 then return end
	local ok, err = pcall(Begin)
	if not ok then Log("ERROR", tostring(err)) end
end)
-- Norway attacks Spain at the end of its own turn: the war must count as Norway's, although Spain comes first in the list of countries.
GameEvents.PlayerTurnStarted.Add(function(p)
	local norway = Find("CIVILIZATION_NORWAY")
	if Game.GetCurrentGameTurn() ~= GameConfiguration.GetStartTurn() + 1 or not norway or p ~= norway + 1 then return end
	Players[norway]:GetDiplomacy():DeclareWarOn(Find("CIVILIZATION_SPAIN"), WarTypes.FORMAL_WAR, true)
end)
GameEvents.CityConquered.Add(function(new, old, _, x, y) Log("CITY TAKEN", "by " .. new, "from " .. old, x .. ":" .. y) end)
-- Which signals arrive, and when? Only the first turns, to keep the log short.
for _, name in ipairs({ "OnWarDeclared", "OnPlayerTurnEnded", "OnGameTurnEnded", "PlayerTurnStarted" }) do
	pcall(function() GameEvents[name].Add(function(...)
		if Game.GetCurrentGameTurn() > GameConfiguration.GetStartTurn() + 3 and name ~= "OnWarDeclared" then return end
		local t = { ... }
		for i = 1, select("#", ...) do t[i] = tostring(t[i]) end
		Log("SIGNAL", name, table.concat(t, ","))
	end) end)
end
